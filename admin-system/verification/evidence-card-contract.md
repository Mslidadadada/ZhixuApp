# 知识星图错题证据卡

GET /api/v1/courses/{course_id}/knowledge/{node_id}/review-evidence?limit=5&offset=0
使用学生 Bearer。返回 {courseId,nodeId,items,total,limit,offset}。
每一条包括：
- questionId, title, wrongCount, lastWrongAt
- source: {materialId,name,excerpt?,start?,end?,page?} | null
- sourceKind: "question" | "related" | "material" | "unavailable"
- canSchedule: boolean（当前题存在且仍关联当前节点，符合新增复测入口；是否有未做变式仍由现有 POST 判断）
- hasVariant: boolean（当前题库中有同节点、题干不同且未作答的题）
- retest: null 或 {status:"scheduled"|"passed"|"failed",questionId,title,taskId:string|null,scheduledAt:string|null,submittedAt:string|null}

原文使用最近错题快照，先查所属课程与有效资料。没有确切引用时，优先展示历史关联的有效资料，否则用节点名称在本课程检索并标记 related。不存在的资源不可跳转。复测必须关联本条原错题。优先保留仍可作答的现有复测任务；展示的作答结果须发生在最近一次答错之后。删除计划不删复测历史。选题、创建、判分直接沿用现有接口。结果不可包含未提交变式题答案。

无可用变式题时，证据卡调用 `POST /assistant/practice-drafts` 并传入 `variantOf` 原错题 ID。生成阶段只返回带引用的草稿。用户确认后，将审核通过的题目作为 `POST /mistakes/{question_id}/retest` 的可选请求体。后端校验同节点与讲义原文，并在一个事务中写入该题和对应复测计划。已有待完成计划时返回原计划。作答后沿用原卡片读取复测结果。
