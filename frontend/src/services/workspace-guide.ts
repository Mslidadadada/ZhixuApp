import Vue from "vue";
import { state } from "../store";
import { request } from "./api";
import { accountScope, assertScope } from "./courses";

interface GuideResponse {
  text: string;
  action: string | null;
  mode: "ai" | "manual";
  checks: string[];
}

export const guideEvents = new Vue();
export const guideState = Vue.observable({ activeStep: "", targetRequest: 0 });

export function recordGuideAction(step: string, courseId: string) {
  if (state.account?.id && courseId) {
    guideEvents.$emit("complete", { step, courseId, accountId: state.account.id });
  }
}

export async function askWorkspaceGuide(body: { question: string; page: string; courseId?: string | null }, signal?: AbortSignal) {
  const scope = accountScope();
  assertScope(scope);
  const result = await request<GuideResponse>("/assistant/workspace-guide", { method: "POST", body, signal });
  assertScope(scope);
  return result;
}
