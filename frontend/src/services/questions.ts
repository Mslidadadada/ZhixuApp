import type { AnswerResult, AnswerSubmission, Mistake, Overview, Page, Question, QuestionDraft, QuestionImport, QuestionImportResult, StudyReport, Task } from "../types/domain";
import { request } from "./api";
import { accountScope, assertScope, loadTasks, mergeTask } from "./courses";

async function list<T>(path: string, params: Record<string, string> = {}) {
  const scope = accountScope();
  assertScope(scope);
  const items: T[] = [];
  let offset = 0;
  while (offset < 10000) {
    const query = new URLSearchParams({ ...params, limit: "100", offset: String(offset) });
    const page = await request<Page<T>>(path + "?" + query);
    assertScope(scope);
    if (!Array.isArray(page.items)) throw new Error("列表响应不完整，请重试。");
    items.push(...page.items);
    offset += page.items.length;
    if (!page.items.length || offset >= page.total) return items;
  }
  throw new Error("数据过多，请缩小查询范围。");
}

export const loadQuestions = (courseId?: string, knowledgeNodeId?: string, taskId?: string) =>
  list<Question>("/questions", {
    ...(courseId ? { courseId } : {}),
    ...(knowledgeNodeId ? { knowledgeNodeId } : {}),
    ...(taskId ? { taskId } : {}),
  });
export async function loadQuestion(id: string) {
  const scope = accountScope();
  const result = await request<Question>("/questions/" + encodeURIComponent(id));
  assertScope(scope);
  return result;
}
export async function importQuestions(courseId: string, body: QuestionImport) {
  const scope = accountScope();
  const result = await request<QuestionImportResult>(
    "/courses/" + encodeURIComponent(courseId) + "/questions/import",
    { method: "POST", body },
  );
  assertScope(scope);
  return result;
}
export async function deleteQuestion(courseId: string, questionId: string) {
  const scope = accountScope();
  assertScope(scope);
  await request(
    `/courses/${encodeURIComponent(courseId)}/questions/${encodeURIComponent(questionId)}`,
    { method: "DELETE" },
  );
  assertScope(scope);
}
export async function submitAnswer(body: AnswerSubmission) {
  const scope = accountScope();
  const result = await request<AnswerResult>("/attempts", { method: "POST", body });
  assertScope(scope);
  if (!result.attempt?.id || !Number.isInteger(result.answer))
    throw new Error("判分结果不完整，请重试保存。");
  if (result.attempt.reviewDecision?.taskId) void loadTasks(true).catch(() => {});
  return result;
}
export const loadMistakes = (courseId?: string, status = "all", knowledgeNodeId?: string) =>
  list<Mistake>("/mistakes", {
    ...(courseId ? { courseId } : {}),
    ...(knowledgeNodeId ? { knowledgeNodeId } : {}),
    status,
  });
async function scheduleMistake(id: string, action: "plan" | "retest", draft?: QuestionDraft) {
  const scope = accountScope();
  const result = await request<{ created: boolean; task: Task }>(
    "/mistakes/" + encodeURIComponent(id) + "/" + action,
    { method: "POST", body: draft },
  );
  assertScope(scope);
  mergeTask(result?.task);
  return result;
}
export const planMistake = (id: string) => scheduleMistake(id, "plan");
export const retestMistake = (id: string, draft?: QuestionDraft) => scheduleMistake(id, "retest", draft);
export async function loadReport(range = "all", courseId?: string) {
  const scope = accountScope();
  const result = await request<StudyReport>(
    "/reports/summary?" +
      new URLSearchParams({ range, ...(courseId ? { courseId } : {}) }),
  );
  assertScope(scope);
  return result;
}
export async function loadOverview() {
  const scope = accountScope();
  const result = await request<Overview>("/overview");
  assertScope(scope);
  return result;
}
