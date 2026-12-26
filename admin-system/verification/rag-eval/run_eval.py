"""Run a controlled evaluation against the configured OpenAI-compatible model."""

import argparse
import asyncio
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import random
import re
import statistics
import sys
from time import perf_counter
import unicodedata
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
BACKEND = ROOT.parent.parent / "backend"
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / ".deps"))
sys.path.insert(0, str(BACKEND))

from dotenv import dotenv_values
import httpx
from app.services import retrieve

ARMS = ("no_retrieval", "current_retrieve", "weighted_alias")
CONTEXT_K = 4
RECALL_K = 3
TEMPERATURE = 0
MAX_TOKENS = 220
CONCURRENCY = 4
ATTEMPT_TIMEOUT = 25
ORDER_SEED = 20261217
SYSTEM = (
    '你是大学计算机网络课程助教。用简短中文直接回答问题。'
    '所给片段支持答案时，请用片段内容，并在 citations 填入真正支持答案的片段编号。'
    '没有支持片段时，未限定讲义或实验的通用知识题可依常识作答，citations 为空。'
    '涉及讲义、课堂实验、记录或其他无法确认的具体信息时，如果片段不足以作答，'
    'answer 只写“资料不足”，citations 为空。切勿猜测这些具体信息或编造引用。'
    '仅输出 JSON 对象，格式为 {"answer":"简短回答","citations":[1,2]}。空引用用 []。'
)

# Domain synonyms are independent of gold evidence IDs and answer labels.
# Canonical concept tokens are added to both sides and used in the heading.
ALIASES = (
    ("域名解析", "dns", "domain name system", "域名系统"),
    ("动态主机配置协议", "dhcp", "dynamic host configuration protocol"),
    ("地址解析协议", "arp", "address resolution protocol"),
    ("超文本传输安全协议", "https", "http over tls", "加密网页"),
    ("安全外壳协议", "ssh", "secure shell", "远程终端登录"),
    ("往返时延", "rtt", "round-trip time", "round trip time", "往返时间"),
    ("用户数据报协议", "udp", "user datagram protocol"),
    ("网络地址转换", "nat", "network address translation"),
    ("最大传输单元", "mtu", "maximum transmission unit"),
    ("虚拟局域网", "vlan", "virtual lan"),
    ("循环冗余校验", "crc", "cyclic redundancy check"),
    ("生存时间", "ttl", "time to live"),
)
STOPWORDS = {"什么", "么是", "如何", "哪个", "怎么", "多少", "讲义", "里的", "中的",
             "是否", "还是", "是哪", "这份", "通常", "具体"}
ASCII_TERM = re.compile(r"[a-z0-9_]{2,}")
CJK_RUN = re.compile(r"[\u4e00-\u9fff]+")


def normalize(value):
    return unicodedata.normalize("NFKC", value).casefold()


def alias_pattern(alias):
    escaped = re.escape(normalize(alias))
    if alias.isascii():
        return re.compile(rf"(?<![a-z0-9_]){escaped}(?![a-z0-9_])")
    return re.compile(escaped)


ALIAS_PATTERNS = [
    (concept, tuple(alias_pattern(value) for value in (concept, *variants)))
    for concept, *variants in ALIASES
]


def features(text):
    text = normalize(text)
    terms = set(ASCII_TERM.findall(text))
    for sequence in CJK_RUN.findall(text):
        for size in (2, 3, 4):
            terms.update(sequence[index:index + size] for index in range(len(sequence) - size + 1))
    concepts = {concept for concept, patterns in ALIAS_PATTERNS
                if any(pattern.search(text) for pattern in patterns)}
    return terms - STOPWORDS, concepts


class WeightedAliasRanker:
    """Score binary lexical matches, rare terms, heading matches and known concepts."""

    def __init__(self, pages):
        self.index = []
        self.frequency = Counter()
        for page in pages:
            title_terms, title_concepts = features(page["heading"])
            body_terms, body_concepts = features(page["text"])
            self.index.append((page, title_terms, body_terms, title_concepts, body_concepts))
            self.frequency.update(title_terms | body_terms)

    def search(self, question):
        query_terms, query_concepts = features(question)
        scored = []
        for page, title_terms, body_terms, title_concepts, body_concepts in self.index:
            shared = query_terms & (title_terms | body_terms)
            score = 0
            for term in sorted(shared):
                idf = 1 + math.log((len(self.index) + 1) / (self.frequency[term] + 1))
                weight = 2 * (term in title_terms) + (term in body_terms)
                score += min(len(term), 4) * idf * weight
            score += 70 * len(query_concepts & title_concepts)
            score += 32 * len(query_concepts & body_concepts)
            if score > 0:
                scored.append((score, page["id"], page["text"]))
        return [{"id": page_id, "excerpt": text}
                for _, page_id, text in sorted(scored, key=lambda item: (-item[0], item[1]))[:CONTEXT_K]]


def save_json(path, data):
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def validate_dataset(dataset):
    pages = {page["id"]: page for page in dataset["corpus"]}
    questions = {case["id"]: case for case in dataset["questions"]}
    if len(pages) != len(dataset["corpus"]) or len(questions) != len(dataset["questions"]):
        raise ValueError("duplicate identifier")
    for page in pages.values():
        if not page["text"] or "\n" in page["text"] or len(page["text"]) > 700:
            raise ValueError("each material must contain one short passage")
    for case in questions.values():
        is_unanswerable = case["type"] == "unanswerable"
        if is_unanswerable != (not case["evidence"]) or is_unanswerable != (not case["required"]):
            raise ValueError("invalid answerability")
        for group in case["evidence"]:
            if not group or set(group) - pages.keys():
                raise ValueError("invalid evidence ID")
        for pattern in case["required"] + case["forbidden"]:
            re.compile(pattern)
    return pages, questions


def build_requests(pages, questions):
    materials = [{"id": page["id"], "name": page["heading"], "text": page["text"], "kind": "TXT"}
                 for page in pages.values()]
    improved = WeightedAliasRanker(pages.values())
    jobs = []
    for case in questions.values():
        question = case["question"]
        original = retrieve(question, materials)
        contexts = {
            "no_retrieval": [],
            "current_retrieve": [{"id": source["materialId"], "excerpt": source["excerpt"]}
                                 for source in original[:CONTEXT_K]],
            "weighted_alias": improved.search(question),
        }
        for arm, sources in contexts.items():
            jobs.append({"case": case["id"], "arm": arm, "sources": sources})
    random.Random(ORDER_SEED).shuffle(jobs)
    return jobs


def model_settings(settings_path):
    names = ("AI_BASE_URL", "AI_API_KEY", "AI_MODEL")
    source = dotenv_values(settings_path, interpolate=False) if settings_path.is_file() else {}
    values = [os.environ.get(name, source.get(name)) for name in names]
    if not all(values):
        raise ValueError("AI_BASE_URL, AI_API_KEY and AI_MODEL must be configured")
    base, key, model = values
    address = urlsplit(base)
    if address.scheme != "https" or not address.hostname or address.username or address.query or address.fragment:
        raise ValueError("AI_BASE_URL must be an HTTPS base URL without credentials, query or fragment")
    return base.rstrip("/") + "/chat/completions", key, model


def model_request(job, pages, case, model):
    context = []
    for index, entry in enumerate(job["sources"], 1):
        page = pages[entry["id"]]
        context.append(f"[{index}] {page['doc']} 第{page['page']}页｜{page['heading']}\n{entry['excerpt']}")
    passages = "\n\n".join(context) or "（无）"
    return {"model": model, "temperature": TEMPERATURE, "max_tokens": MAX_TOKENS,
            "response_format": {"type": "json_object"},
            "messages": [{"role": "system", "content": SYSTEM},
                         {"role": "user", "content": f"问题：{case['question']}\n\n资料片段：\n{passages}"}]}


def parse_answer(content):
    if not isinstance(content, str):
        raise ValueError("no content")
    if len(content) > 2048:
        raise ValueError("unexpectedly large answer")
    parsed = json.loads(content)
    if not isinstance(parsed, dict):
        raise ValueError("invalid answer")
    answer, citations = parsed.get("answer"), parsed.get("citations")
    if not isinstance(answer, str) or not answer.strip() or not isinstance(citations, list):
        raise ValueError("invalid answer or citations")
    if not all(type(citation) is int for citation in citations):
        raise ValueError("noninteger citation")
    return answer, citations


async def request_job(client, throttle, endpoint, key, request, job):
    started = perf_counter()
    errors = []
    async with throttle:
        started = perf_counter()
        for attempt in (1, 2):
            try:
                async with asyncio.timeout(ATTEMPT_TIMEOUT):
                    response = await client.post(endpoint, headers={"Authorization": "Bearer " + key}, json=request)
                    status = response.status_code
                    if status != 200:
                        errors.append(f"HTTP_{status}")
                        if status not in (408, 425, 429) and status < 500:
                            break
                    else:
                        payload = response.json()
                        choice = payload["choices"][0]
                        content = choice["message"].get("content")
                        if isinstance(content, str) and key in content:
                            errors.append("RESPONSE_REDACTED")
                            break
                        try:
                            answer, citations = parse_answer(content)
                        except (TypeError, ValueError):
                            # Retain completed model responses that fail the agreed output contract.
                            return {**job, "state": "format_error", "attempt": attempt,
                                    "errors": errors + ["MODEL_FORMAT"],
                                    "finish_reason": choice.get("finish_reason"),
                                    "raw_content": content[:2048] if isinstance(content, str) else None,
                                    "ms": round((perf_counter() - started) * 1000)}
                        counts = payload.get("usage") or {}
                        return {**job, "state": "ok", "attempt": attempt, "errors": errors,
                                "answer": answer, "citations": citations, "raw_content": content,
                                "finish_reason": choice.get("finish_reason"),
                                "usage": {k: v for k, v in counts.items()
                                          if k in ("prompt_tokens", "completion_tokens", "total_tokens")
                                          and type(v) is int},
                                "ms": round((perf_counter() - started) * 1000)}
            except (TimeoutError, httpx.TimeoutException):
                errors.append("TIMEOUT")
            except httpx.RequestError as error:
                errors.append(type(error).__name__)
            except (AttributeError, IndexError, KeyError, TypeError, ValueError):
                errors.append("INVALID_PROVIDER_RESPONSE")
                break
            if attempt == 1:
                await asyncio.sleep(1)
    return {**job, "state": "request_error", "attempt": attempt, "errors": errors,
            "ms": round((perf_counter() - started) * 1000)}


def score(job, case):
    labels = case["evidence"]
    available = [entry["id"] for entry in job["sources"]]
    top = set(available[:RECALL_K])
    covered = sum(bool(top & set(group)) for group in labels)
    job["retrieval_hits"] = covered
    job["retrieval_expected"] = len(labels)
    if job["state"] == "request_error":
        return
    if job["state"] == "format_error":
        job["answer_correct"] = False
        job["citation_correct"] = False
        return
    answer = re.sub(r"\s+", "", normalize(job["answer"]))
    citations = job["citations"]
    valid_numbers = all(1 <= count <= len(available) for count in citations)
    selected = {available[count - 1] for count in citations if 1 <= count <= len(available)}
    if labels:
        job["answer_correct"] = (all(re.search(rule, answer) for rule in case["required"])
                                 and not any(re.search(rule, answer) for rule in case["forbidden"]))
        relevant = set().union(*map(set, labels))
        job["citation_correct"] = (valid_numbers and selected <= relevant
                                   and all(selected & set(group) for group in labels))
    else:
        job["answer_correct"] = answer.strip("。！.!") == "资料不足"
        job["citation_correct"] = not citations


def tally(rows, field):
    values = [row[field] for row in rows if field in row]
    return {"numerator": sum(values), "denominator": len(values)}


def summarize(rows, questions):
    output = {}
    for arm in ARMS:
        entries = [row for row in rows if row["arm"] == arm]
        answerable = [row for row in entries if questions[row["case"]]["evidence"]]
        unanswerable = [row for row in entries if not questions[row["case"]]["evidence"]]
        timings = [row["ms"] for row in entries if row["state"] == "ok"]
        output[arm] = {
            "states": dict(Counter(row["state"] for row in entries)),
            "request_errors": dict(Counter(error for row in entries if row["state"] == "request_error"
                                           for error in row["errors"])),
            "answer_correct": tally(entries, "answer_correct"),
            "answerable_correct": tally(answerable, "answer_correct"),
            "unanswerable_correct": tally(unanswerable, "answer_correct"),
            "citation_correct_answerable": tally(answerable, "citation_correct"),
            "citation_empty_unanswerable": tally(unanswerable, "citation_correct"),
            "recall_at_3": {"numerator": sum(row["retrieval_hits"] for row in answerable),
                            "denominator": sum(row["retrieval_expected"] for row in answerable)},
            "full_evidence_at_3": {"numerator": sum(row["retrieval_hits"] == row["retrieval_expected"]
                                                    for row in answerable), "denominator": len(answerable)},
            "joint_correct_answerable": tally(
                [{"joint": row["answer_correct"] and row["citation_correct"]}
                 for row in answerable if "answer_correct" in row], "joint"
            ),
            "answer_correct_by_type": {
                category: tally([row for row in entries if questions[row["case"]]["type"] == category],
                                "answer_correct")
                for category in sorted({case["type"] for case in questions.values()})
            },
            "median_success_ms": round(statistics.median(timings)) if timings else None,
        }
    return output


async def run(args, pages, questions, jobs, manifest):
    args.output_dir.mkdir(parents=True, exist_ok=False)
    save_json(args.output_dir / "manifest.json", manifest)
    save_json(args.output_dir / "retrieval.json", jobs)
    endpoint, key, model = model_settings(args.settings_file)
    manifest["model"] = model
    save_json(args.output_dir / "manifest.json", manifest)
    rows = []
    async with httpx.AsyncClient(follow_redirects=False, timeout=ATTEMPT_TIMEOUT,
                                 limits=httpx.Limits(max_connections=CONCURRENCY)) as client:
        throttle = asyncio.Semaphore(CONCURRENCY)
        tasks = [asyncio.create_task(request_job(client, throttle, endpoint, key,
                                                 model_request(job, pages, questions[job["case"]], model), job))
                 for job in jobs]
        with (args.output_dir / "responses.jsonl").open("w", encoding="utf-8", newline="\n") as output:
            for task in asyncio.as_completed(tasks):
                row = await task
                score(row, questions[row["case"]])
                rows.append(row)
                output.write(json.dumps(row, ensure_ascii=False) + "\n")
                output.flush()
                if len(rows) % 12 == 0 or len(rows) == len(jobs):
                    counts = dict(Counter(item["state"] for item in rows))
                    print(f"{len(rows)}/{len(jobs)} {counts}", flush=True)
    metrics = summarize(rows, questions)
    save_json(args.output_dir / "metrics.json", metrics)
    return 1 if any(row["state"] == "request_error" for row in rows) else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--settings-file", type=Path, default=(BACKEND / ".env"))
    parser.add_argument("--retrieve-only", action="store_true")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "results")
    args = parser.parse_args()
    dataset_path = ROOT / "dataset.json"
    pages, questions = validate_dataset(json.loads(dataset_path.read_text(encoding="utf-8")))
    jobs = build_requests(pages, questions)
    manifest = {"started_utc": datetime.now(timezone.utc).isoformat(), "dataset_sha256": digest(dataset_path),
                "runner_sha256": digest(Path(__file__)), "baseline_services_sha256": digest(BACKEND / "app/services.py"),
                "questions": len(questions), "passages": len(pages), "temperature": TEMPERATURE,
                "max_tokens": MAX_TOKENS, "context_k": CONTEXT_K, "recall_k": RECALL_K,
                "concurrency": CONCURRENCY, "attempt_timeout_seconds": ATTEMPT_TIMEOUT,
                "max_retries": 1, "order_seed": ORDER_SEED, "arms": ARMS, "system_prompt": SYSTEM}
    if args.retrieve_only:
        for job in jobs:
            job["state"] = "request_error"
            job["errors"] = []
            score(job, questions[job["case"]])
        metrics = summarize(jobs, questions)
        print(json.dumps({arm: output["recall_at_3"] for arm, output in metrics.items()}))
        return 0
    return asyncio.run(run(args, pages, questions, jobs, manifest))


if __name__ == "__main__":
    sys.exit(main())
