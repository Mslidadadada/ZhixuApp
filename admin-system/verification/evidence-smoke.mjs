import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { mkdir } from "node:fs/promises";
import { createServer } from "node:net";
import { createRequire } from "node:module";
import path from "node:path";

const root = process.cwd();
const frontend = path.join(root,"frontend");
const backend = path.join(root,"admin-system","backend");
const require = createRequire(path.join(frontend,"package.json"));
const { chromium } = require("playwright");

async function freePort() {
  const listener = createServer();
  await new Promise((resolve) => listener.listen(0,"127.0.0.1",resolve));
  const port = listener.address().port;
  await new Promise((resolve,reject) => listener.close((failure) => failure ? reject(failure) : resolve()));
  return port;
}

const backendPort = await freePort();
const frontendPort = await freePort();
const ui = "http://127.0.0.1:" + frontendPort;
const api = "http://127.0.0.1:" + backendPort + "/api/v1";
const processes = [];

function start(executable, args, cwd, env = {}, input) {
  const child = spawn(executable,args,{cwd,env:{...process.env,...env},stdio:["pipe","pipe","pipe"],windowsHide:true});
  processes.push(child);
  let output = "";
  for (const stream of [child.stdout,child.stderr]) stream.on("data", (data) => { output += data; });
  child.stdin.end(input);
  return {child,get output(){return output;}};
}

async function waitForServer(url, process) {
  for (let step=0; step<120; step++) {
    if (process.child.exitCode !== null) throw new Error(process.output);
    try {
      if ((await fetch(url)).ok) return;
    } catch {}
    await new Promise((resolve) => setTimeout(resolve,100));
  }
  throw new Error("Server startup timed out.\n"+process.output);
}

let token;
async function request(endpoint, method="GET", body) {
  const headers = new Headers();
  if (token) headers.set("Authorization", "Bearer " + token);
  if (body && !(body instanceof FormData)) headers.set("Content-Type","application/json");
  const data = body && !(body instanceof FormData) ? JSON.stringify(body) : body;
  const response = await fetch(api + endpoint,{method,headers,body:data});
  const payload = await response.json();
  assert.ok(response.ok, method + " " + endpoint + ": " + JSON.stringify(payload));
  return payload;
}

const liveSettings = process.env.ZHIXU_RETEST_AI_SETTINGS;
let browser;
try {
  const apiProcess = start(path.join(backend,".venv","Scripts","python.exe"),["-B","-"],backend,{}, `
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit
from dotenv import dotenv_values
from app import practice_drafts
from app.config import Settings
from app.main import create_app
from scripts.admin_demo import demo_database
import uvicorn

def fixture_completion(*args, **kwargs):
    return json.dumps({'questions': [{
        'title': '发送端已满足快速重传条件，接下来应优先做什么？',
        'options': ['立即重发推断丢失的数据段', '一直等待超时', '关闭连接', '重发所有历史数据段'],
        'answer': 0,
        'explanation': '快速重传直接重发推断丢失的数据段，无需等待重传超时。',
        'sourceIndex': 1,
    }]}, ensure_ascii=False)

if settings_path := os.getenv('ZHIXU_RETEST_AI_SETTINGS'):
    config = dotenv_values(settings_path, interpolate=False)
    base, key, model = [config.get(name) for name in ('AI_BASE_URL', 'AI_API_KEY', 'AI_MODEL')]
    address = urlsplit(base or '')
    if not key or not model or address.scheme != 'https' or not address.hostname or address.username or address.query or address.fragment:
        raise ValueError('Live AI settings are incomplete or the provider URL is invalid.')
else:
    base, key, model = 'https://fixture.invalid', 'test-only', 'fixture-draft'
    practice_drafts.model_completion = fixture_completion

with TemporaryDirectory() as directory:
    db = demo_database(Path(directory) / 'smoke.db')
    try:
        settings = Settings(ai_api_key=key, ai_model=model, ai_base_url=base.rstrip('/'),
                            demo_enabled=True, cors_origins=['${ui}'])
        uvicorn.run(create_app(settings, database=db), host='127.0.0.1', port=${backendPort}, log_level='warning')
    finally:
        db.close()
`);
  const uiProcess = start(process.execPath,["node_modules/vite/bin/vite.js","--host","127.0.0.1","--port",String(frontendPort),"--strictPort"],frontend,{VITE_API_BASE_URL:api});
  await Promise.all([waitForServer(api + "/health",apiProcess),waitForServer(ui,uiProcess)]);
  const login=await request("/auth/demo","POST");
  token=login.accessToken;
  const course=(await request("/courses","POST",{name:"错题证据卡验收"})).id;
  const node="review-tcp";
  await request("/courses/"+course+"/knowledge","PUT",{title:"传输层星图",revision:0,nodes:[{id:node,label:"TCP 可靠传输",x:120,y:110}],links:[]});
  const prefix="传输层复习\n";
  const excerpt="TCP 收到三个重复 ACK 时可触发快速重传。";
  const form=new FormData();
  form.append("file",new Blob([prefix+excerpt],{type:"text/plain"}),"运输层讲义.txt");
  const material=await request("/courses/"+course+"/materials","POST",form);
  const add=(title,extra={})=>request("/courses/"+course+"/questions","POST",{
    title,options:["三个","一个"],answer:0,explanation:excerpt,point:"TCP 可靠传输",knowledgeNodeId:node,...extra
  });
  const wrong=await add("通常需要多少个重复 ACK 才触发快速重传？",{
    source:material.id,sourceEvidence:{materialId:material.id,name:material.name,excerpt,start:prefix.length,end:prefix.length+excerpt.length}
  });
  const variant=await add("发送端触发快速重传时已经收到几个重复确认？");
  await request("/attempts","POST",{questionId:wrong.id,choice:1,submissionId:"evidence-smoke-wrong"});

  browser=await chromium.launch({headless:true,executablePath:process.env.ZHIXU_SMOKE_CHROMIUM});
  const page=await browser.newPage({viewport:{width:1360,height:900},reducedMotion:"reduce"});
  const errors=[];
  page.on("pageerror",(error)=>errors.push(String(error)));
  const initialize = ({token,userId}) => {
    sessionStorage.setItem("zhixu-api-token",token);
    localStorage.setItem("zhixu-workspace-guide:"+userId,JSON.stringify({seen:true,active:false,step:0,courseId:""}));
  };
  await page.addInitScript(initialize,{token,userId:login.user.id});
  await page.goto(ui+"/#/app/knowledge?course="+course);
  await page.getByRole("heading",{name:"错题证据卡",exact:true}).waitFor({timeout:12000});
  const card=page.getByRole("region",{name:"错题证据卡"});
  await card.getByText(wrong.title,{exact:true}).waitFor();
  await card.getByText(excerpt,{exact:true}).waitFor();
  await card.getByRole("link",{name:/查看讲义/}).click();
  await page.waitForURL(/\/app\/studio/);
  await page.locator(".source-highlight-text").filter({hasText:excerpt}).waitFor();
  await page.getByRole("link",{name:"返回错题证据卡"}).click();
  await card.getByRole("button",{name:"安排变式复测"}).click();
  await card.getByText(variant.title,{exact:true}).waitFor();
  await card.getByRole("link",{name:"开始变式复测"}).click();
  await page.getByRole("heading",{name:variant.title,exact:true}).waitFor();
  await page.getByRole("radio",{name:/三个/}).check();
  await page.getByRole("button",{name:"提交答案"}).click();
  await page.getByRole("heading",{name:"理解得很准确"}).waitFor();
  await page.getByRole("link",{name:"返回错题证据卡",exact:true}).click();
  await card.getByText("复测通过",{exact:true}).waitFor();
  await card.getByText(variant.title,{exact:true}).waitFor();
  await mkdir(path.join(root,"admin-system","verification","screenshots"),{recursive:true});
  await page.screenshot({path:path.join(root,"admin-system","verification","screenshots","review-evidence.png"),animations:"disabled"});
  assert.deepEqual(errors,[]);

  const mobile=await browser.newPage({viewport:{width:390,height:840},isMobile:true,hasTouch:true,reducedMotion:"reduce"});
  await mobile.addInitScript(initialize,{token,userId:login.user.id});
  await mobile.goto(ui+"/#/app/knowledge?course="+course+"&node="+node);
  const mobileGuide=mobile.getByRole("button",{name:"稍后再说",exact:true});
  if (await mobileGuide.isVisible()) await mobileGuide.click();
  await mobile.getByRole("button",{name:"查看错题证据卡",exact:true}).click();
  const mobileCard=mobile.getByRole("region",{name:"错题证据卡"});
  await mobileCard.getByText("复测通过",{exact:true}).waitFor();
  assert.equal(await mobile.getByRole("heading",{name:"错题证据卡",exact:true}).evaluate((heading)=>document.activeElement===heading),true);
  await mobile.screenshot({path:path.join(root,"admin-system","verification","screenshots","review-evidence-mobile.png"),animations:"disabled"});
  console.log("Browser passed graph → wrong answer → highlighted lecture → variant → retest result.");

  const emptyCourse = (await request("/courses", "POST", { name: "无预置变式题验收" })).id;
  const emptyGraph = "/courses/" + emptyCourse + "/knowledge";
  await request(emptyGraph, "PUT", {
    title: "TCP 传输", revision: 0, nodes: [{ id: node, label: "TCP 快速重传", x: 120, y: 110 }], links: [],
  });
  const draftText = "TCP 快速重传：发送端收到三个重复 ACK 后，应立即重发推断丢失的数据段，无需等待重传超时。";
  const draftForm = new FormData();
  draftForm.append("file", new Blob([draftText], { type: "text/plain" }), "TCP快速重传讲义.txt");
  const draftMaterial = await request("/courses/" + emptyCourse + "/materials", "POST", draftForm);
  const origin = await request("/courses/" + emptyCourse + "/questions", "POST", {
    title: "TCP 通常收到几个重复 ACK 才触发快速重传？",
    options: ["三个", "一个"], answer: 0, explanation: draftText, point: "TCP 快速重传", knowledgeNodeId: node,
    source: draftMaterial.id, sourceEvidence: {
      materialId: draftMaterial.id, name: draftMaterial.name, excerpt: draftText, start: 0, end: draftText.length,
    },
  });
  const bank = "/questions?courseId=" + emptyCourse;
  assert.equal((await request(bank)).total, 1);
  await page.goto(ui + "/#/app/practice?course=" + emptyCourse + "&question=" + origin.id);
  await page.getByRole("radio", { name: /一个/ }).check();
  const [wrongAttempt] = await Promise.all([
    page.waitForResponse((response) => response.url().endsWith("/attempts")),
    page.getByRole("button", { name: "提交答案" }).click(),
  ]);
  assert.equal((await wrongAttempt.json()).attempt.correct, false);
  await page.goto(ui + "/#/app/knowledge?course=" + emptyCourse + "&node=" + node);
  await card.getByText("题库还没有可用变式题。").waitFor();
  const [generated] = await Promise.all([
    Promise.race([
      page.waitForResponse((response) => new URL(response.url()).pathname.endsWith("/assistant/practice-drafts"), { timeout: 58000 }),
      card.getByRole("alert").waitFor({ timeout: 58000 }).then(async () => {
        throw new Error("Draft generation UI: " + await card.getByRole("alert").innerText());
      }),
    ]),
    card.getByRole("button", { name: "生成变式草稿" }).click(),
  ]);
  assert.ok(generated.ok(), "Draft generation: " + generated.status() + " " + await generated.text());
  const [draft] = (await generated.json()).questions;
  const review = page.getByRole("dialog", { name: "审核变式草稿" });
  await review.getByText(draft.title, { exact: true }).waitFor();
  await review.getByText("参考答案", { exact: true }).waitFor();
  assert.equal(draft.sourceEvidence.materialId, draftMaterial.id);
  assert.equal((await request(bank)).total, 1);
  await review.getByRole("button", { name: "确认并安排复测" }).click();
  await card.getByText(draft.title, { exact: true }).waitFor();
  await card.getByText("待复测", { exact: true }).waitFor();
  assert.equal((await request(bank)).total, 2);
  await card.getByRole("link", { name: "开始变式复测" }).click();
  await page.getByRole("heading", { name: draft.title, exact: true }).waitFor();
  await page.getByRole("radio").nth(draft.answer).check();
  await page.getByRole("button", { name: "提交答案" }).click();
  await page.getByRole("heading", { name: "理解得很准确" }).waitFor();
  await page.getByRole("link", { name: "返回错题证据卡", exact: true }).click();
  const originalCard = card.locator(".evidence-entry").filter({ hasText: origin.title });
  await originalCard.getByText("复测通过", { exact: true }).waitFor();
  await page.reload();
  const passed = originalCard.getByText("复测通过", { exact: true });
  await passed.waitFor();
  await passed.evaluate((element) => element.scrollIntoView({ block: "center" }));
  const evidenceName = liveSettings ? "review-evidence-draft-passed.png" : "review-evidence-draft-passed-fixture.png";
  await page.screenshot({path:path.join(root,"admin-system","verification","screenshots",evidenceName),animations:"disabled"});
  assert.deepEqual(errors, []);
  console.log("Browser passed a course with no pre-seeded variant: wrong answer → draft → approval → retest → original card ("
    + (liveSettings ? "live model" : "fixture model") + ").");
  console.log("Reviewed draft: " + draft.title + " | " + draft.options[draft.answer] + " | " + draft.sourceEvidence.excerpt);
} finally {
  await browser?.close();
  for (const process of processes) process.kill();
}
