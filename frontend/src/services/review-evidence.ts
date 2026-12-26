import type { Page, ReviewDecision, SourceEvidence } from "../types/domain";
import { request } from "./api";
import { accountScope, assertScope } from "./courses";

export interface ReviewRetest {
  status: "scheduled" | "passed" | "failed";
  questionId: string;
  title: string;
  taskId: string | null;
  scheduledAt: string | null;
  submittedAt: string | null;
}

export interface ReviewEvidence {
  reviewDecision?: ReviewDecision | null;
  questionId: string;
  title: string;
  wrongCount: number;
  lastWrongAt: string;
  source: SourceEvidence | null;
  sourceKind: "question" | "related" | "material" | "unavailable";
  canSchedule: boolean;
  hasVariant: boolean;
  retest: ReviewRetest | null;
}

export interface ReviewEvidencePage extends Page<ReviewEvidence> {
  courseId: string;
  nodeId: string;
  limit: number;
  offset: number;
}

export async function loadReviewEvidence(courseId: string, nodeId: string, offset: number, signal: AbortSignal) {
  const scope = accountScope();
  assertScope(scope);
  const params = new URLSearchParams({ limit: "5", offset: String(offset) });
  const path = "/courses/" + encodeURIComponent(courseId) + "/knowledge/" + encodeURIComponent(nodeId);
  const page = await request<ReviewEvidencePage>(path + "/review-evidence?" + params, { signal });
  assertScope(scope);
  if (page?.courseId !== courseId || page?.nodeId !== nodeId || !Array.isArray(page.items))
    throw new Error("错题证据响应不完整，请重新加载。");
  return page;
}
