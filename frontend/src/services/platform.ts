import Vue from "vue";
import type { Attempt, ChatTurn, Course, GraphLink, GraphNode, GraphParts, Page, Profile, Question, QuestionDraft } from "../types/domain";
import type { RequestOptions } from "./http";

interface AssistantQuestion {
  courseId: string;
  question: string;
  materialId?: string | null;
}
import { request } from "./api";
import { state, persist } from "../store";
import { accountScope, assertScope } from "./courses";

async function accountRequest<T = unknown>(path: string, options?: RequestOptions) {
  const scope = accountScope();
  assertScope(scope);
  const result = await request<T>(path, options);
  assertScope(scope);
  return result;
}
export const getHealth = () => request<{ status: string; database?: string }>("/health");
export const getProfile = () => accountRequest<Profile>("/profile");
export const exportAccountData = () => accountRequest("/data/export");
export const resetAccountData = () =>
  accountRequest("/data/reset", {
    method: "POST",
    body: { confirm: "RESET_MY_LEARNING_DATA", seedDemo: false },
  });
export const createSingleQuestion = (courseId: string, body: QuestionDraft & { knowledgeNodeId?: string }) =>
  accountRequest<Question>("/courses/" + encodeURIComponent(courseId) + "/questions", {
    method: "POST",
    body,
  });
export const loadAttemptPage = (courseId: string, offset = 0) =>
  accountRequest<Page<Attempt>>(
    "/attempts?" +
      new URLSearchParams({
        limit: "20",
        offset: String(offset),
        ...(courseId ? { courseId } : {}),
      }),
  );
export const askAccountAssistant = (body: AssistantQuestion, signal?: AbortSignal) =>
  accountRequest<ChatTurn>("/assistant/ask", { method: "POST", body, signal, timeout: 55000 });
export const prepareChatQuestions = (chatId: string, signal?: AbortSignal) =>
  accountRequest<{ questions: QuestionDraft[] }>("/assistant/history/" + encodeURIComponent(chatId) + "/question-drafts", {
    method: "POST", signal, timeout: 55000,
  });
export function askAccountImage(courseId: string, question: string, file: File, requestId: string, signal?: AbortSignal) {
  const body = new FormData();
  body.append("courseId", courseId);
  body.append("image", file);
  body.append("requestId", requestId);
  if (question) body.append("question", question);
  return accountRequest<ChatTurn>("/assistant/ask-image", { method: "POST", body, signal, timeout: 65000 });
}
export async function loadAssistantHistory(courseId: string) {
  const rows: ChatTurn[] = [];
  let offset = 0;
  while (offset < 1000) {
    const page = await accountRequest<Page<ChatTurn>>(
      "/assistant/history?" +
        new URLSearchParams({ courseId, limit: "100", offset: String(offset) }),
    );
    if (!Array.isArray(page.items)) throw new Error("问答历史格式不完整");
    rows.push(...page.items);
    offset += page.items.length;
    if (!page.items.length || offset >= page.total) return rows.reverse();
  }
  return rows.reverse();
}
export const loadGraphPreview = (courseId: string) =>
  accountRequest<GraphParts>("/knowledge?" + new URLSearchParams({ courseId }));
export async function addGraphNode(courseId: string, body: Omit<GraphNode, "id">) {
  const result = await accountRequest(
    "/courses/" + encodeURIComponent(courseId) + "/knowledge/nodes",
    { method: "POST", body },
  );
  Vue.delete(state.knowledgeGraphs, courseId);
  return result;
}
export async function addGraphEdge(courseId: string, body: GraphLink) {
  const result = await accountRequest(
    "/courses/" + encodeURIComponent(courseId) + "/knowledge/edges",
    { method: "POST", body },
  );
  Vue.delete(state.knowledgeGraphs, courseId);
  return result;
}
export async function deleteAccountCourse(course: Pick<Course, "id">) {
  await accountRequest("/courses/" + encodeURIComponent(course.id), {
    method: "DELETE",
  });
  state.materials
    .filter((m) => m.courseId === course.id)
    .forEach((m) => {
      if (m.url) URL.revokeObjectURL(m.url);
    });
  state.courses = state.courses.filter((c) => c.id !== course.id);
  state.materials = state.materials.filter((m) => m.courseId !== course.id);
  state.attempts = state.attempts.filter((a) => a.courseId !== course.id);
  Vue.delete(state.knowledgeGraphs, course.id);
  if (state.knowledgeCourseId === course.id) {
    state.knowledgeCourseId = "";
    state.knowledgeGraph = null;
  }
  state.tasksLoaded = false;
  persist();
}

export function downloadJson(value: unknown, filename: string) {
  const url = URL.createObjectURL(
    new Blob([JSON.stringify(value, null, 2)], {
      type: "application/json;charset=utf-8",
    }),
  );
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
