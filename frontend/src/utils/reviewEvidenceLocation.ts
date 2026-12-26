import type { Route } from "vue-router";

export function evidenceReturnLocation(query: Route["query"], courseId: string) {
  const nodeId = query.evidenceNode;
  if (typeof nodeId !== "string" || !nodeId || query.course !== courseId) return null;
  const result: Record<string, string> = { course: courseId, node: nodeId };
  if (typeof query.evidenceQuestion === "string" && query.evidenceQuestion)
    result.evidenceQuestion = query.evidenceQuestion;
  if (typeof query.evidenceOffset === "string" && query.evidenceOffset)
    result.evidenceOffset = query.evidenceOffset;
  return { path: "/app/knowledge", query: result };
}
