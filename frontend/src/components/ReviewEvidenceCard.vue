<template>
  <section class="panel review-evidence" aria-labelledby="review-evidence-title">
    <div class="panel-heading">
      <h2 id="review-evidence-title" tabindex="-1">错题证据卡</h2>
      <span v-if="page && page.total" class="badge">{{ page.total }} 道错题</span>
    </div>
    <p class="small muted evidence-node">{{ nodeLabel }}</p>
    <p v-if="loading" role="status" class="evidence-feedback muted">正在读取错题和复测记录…</p>
    <div v-else-if="loadError" class="evidence-feedback">
      <p class="error-message" role="alert">{{ loadError }}</p>
      <button type="button" class="text-button" @click="retry">重新加载</button>
    </div>
    <p v-else-if="page && !page.items.length" class="evidence-feedback muted">
      这页没有错题记录。完成知识点练习后，可以在这里回看错题与复测结果。
    </p>
    <div v-else-if="page" class="evidence-list">
      <article v-for="item in page.items" :key="item.questionId" class="evidence-entry">
        <button type="button" class="evidence-toggle" :aria-expanded="openId === item.questionId ? 'true' : 'false'"
          :aria-controls="'review-evidence-' + item.questionId"
          @click="openId = openId === item.questionId ? '' : item.questionId">
          <span><strong>{{ item.title }}</strong><small>答错 {{ item.wrongCount }} 次</small></span>
          <span class="evidence-expand" aria-hidden="true">{{ openId === item.questionId ? '−' : '+' }}</span>
        </button>
        <div v-show="openId === item.questionId" :id="'review-evidence-' + item.questionId" class="evidence-detail">
          <p class="small muted">最近答错 {{ formatDate(item.lastWrongAt) }}</p>
          <ReviewDecisionNote v-if="item.reviewDecision" :course-id="courseId" :decision="item.reviewDecision" />
          <div class="evidence-step">
            <h3>讲义原文</h3>
            <template v-if="item.source">
              <p class="small muted">{{ sourceLabels[item.sourceKind] }}</p>
              <blockquote v-if="item.source.excerpt">{{ item.source.excerpt }}</blockquote>
              <router-link :to="sourceLocation(item)" class="text-button">
                查看讲义 · {{ item.source.name }}{{ item.source.page ? ' · 第 ' + item.source.page + ' 页' : '' }}
              </router-link>
            </template>
            <p v-else class="small muted">暂无可定位的讲义片段。</p>
          </div>
          <div class="evidence-step">
            <h3>变式题与复测</h3>
            <template v-if="item.retest">
              <p class="evidence-variant">{{ item.retest.title }}</p>
              <span class="badge" :class="{ amber: item.retest.status === 'failed' }" role="status">
                {{ retestLabels[item.retest.status] }}
              </span>
              <p v-if="item.retest.submittedAt" class="small muted">作答于 {{ formatDate(item.retest.submittedAt) }}</p>
              <p v-else-if="item.retest.scheduledAt" class="small muted">提醒时间 {{ formatDate(item.retest.scheduledAt) }}</p>
              <router-link v-if="item.retest.status === 'scheduled' && item.retest.taskId"
                :to="practiceLocation(item)" class="button primary evidence-action">
                开始变式复测
              </router-link>
            </template>
            <p v-else class="small muted">尚未安排这道错题的变式复测。</p>
            <template v-if="item.canSchedule && item.retest?.status !== 'scheduled' && item.retest?.status !== 'passed'">
              <button v-if="item.hasVariant" type="button" class="button secondary evidence-action"
                :disabled="!!pendingId" @click="schedule(item.questionId)">
                {{ pendingId === item.questionId ? '正在安排…' : item.retest ? '再安排一次' : '安排变式复测' }}
              </button>
              <template v-else>
                <p class="small muted">题库还没有可用变式题。</p>
                <button type="button" class="button secondary evidence-action"
                  :disabled="!!pendingId" @click="generate(item)">
                  {{ pendingId === item.questionId ? '正在生成…' : '生成变式草稿' }}
                </button>
              </template>
            </template>
            <p v-if="actionError && actionId === item.questionId" class="error-message" role="alert">{{ actionError }}</p>
          </div>
        </div>
      </article>
    </div>
    <nav v-if="page && page.total > page.limit" class="evidence-pages" aria-label="错题证据分页">
      <button type="button" class="text-button" :disabled="loading || !!pendingId || page.offset === 0" @click="previous">上一页</button>
      <span class="small muted">{{ page.offset / page.limit + 1 }} / {{ Math.ceil(page.total / page.limit) }}</span>
      <button type="button" class="text-button" :disabled="loading || !!pendingId || page.offset + page.limit >= page.total" @click="next">下一页</button>
    </nav>
    <AppModal v-if="draftReview" title="审核变式草稿" @close="closeDraft">
      <p class="small muted">核对题目、答案和讲义原文后，确认安排复测。</p>
      <h3 class="evidence-variant">{{ draftReview.draft.title }}</h3>
      <ol class="tw-list-decimal tw-pl-5 evidence-variant">
        <li v-for="option in draftReview.draft.options" :key="option">{{ option }}</li>
      </ol>
      <p><strong>参考答案</strong> {{ draftReview.draft.options[draftReview.draft.answer] }}</p>
      <p class="evidence-variant">{{ draftReview.draft.explanation }}</p>
      <figure v-if="draftReview.draft.sourceEvidence" class="evidence-step">
        <figcaption class="small muted">
          {{ draftReview.draft.sourceEvidence.name }}
          {{ draftReview.draft.sourceEvidence.page ? ' · 第 ' + draftReview.draft.sourceEvidence.page + ' 页' : '' }}
        </figcaption>
        <p class="evidence-variant">{{ draftReview.draft.sourceEvidence.excerpt }}</p>
      </figure>
      <p v-if="draftError" class="error-message" role="alert">{{ draftError }}</p>
      <div class="modal-actions">
        <button type="button" class="button secondary" :disabled="!!pendingId" @click="closeDraft">取消</button>
        <button type="button" class="button primary" :disabled="!!pendingId" @click="approveDraft">
          {{ pendingId ? '正在安排…' : '确认并安排复测' }}
        </button>
      </div>
    </AppModal>
  </section>
</template>

<script lang="ts">
import { defineComponent, onBeforeUnmount, onMounted, ref } from "vue";
import { loadReviewEvidence, type ReviewEvidence, type ReviewEvidencePage, type ReviewRetest } from "../services/review-evidence";
import { retestMistake } from "../services/questions";
import { generatePracticeDrafts } from "../services/question-authoring";
import type { QuestionDraft } from "../types/domain";
import { studioSourceLocation } from "../utils/sourceLocation";
import AppModal from "./AppModal.vue";
import ReviewDecisionNote from "./ReviewDecisionNote.vue";

const sourceLabels = {
  question: "答错时记录的题目引用",
  related: "按知识点找到的相关讲义",
  material: "这道题关联的资料",
  unavailable: "",
};
const retestLabels = {
  scheduled: "待复测",
  passed: "复测通过",
  failed: "复测未通过",
};
const dateFormat = new Intl.DateTimeFormat("zh-CN", { dateStyle: "medium", timeStyle: "short" });

export default defineComponent({
  name: "ReviewEvidenceCard",
  components: { AppModal, ReviewDecisionNote },
  props: {
    courseId: { type: String, required: true },
    nodeId: { type: String, required: true },
    nodeLabel: { type: String, required: true },
    initialQuestion: { type: String, default: "" },
    initialOffset: { type: Number, default: 0 },
  },
  setup(props) {
    const page = ref<ReviewEvidencePage | null>(null);
    const loading = ref(true);
    const loadError = ref("");
    const actionId = ref("");
    const actionError = ref("");
    const pendingId = ref("");
    const openId = ref("");
    const draftReview = ref<{ questionId: string; draft: QuestionDraft } | null>(null);
    const draftError = ref("");
    let controller: AbortController | null = null;
    let draftController: AbortController | null = null;
    let requestedOffset = 0;
    let active = true;

    async function load(offset = 0, preferredId = "") {
      requestedOffset = offset;
      controller?.abort();
      const current = new AbortController();
      controller = current;
      loading.value = true;
      loadError.value = "";
      try {
        const result = await loadReviewEvidence(props.courseId, props.nodeId, offset, current.signal);
        if (!active || current.signal.aborted) return;
        if (offset > 0 && !result.items.length) {
          await load(0, preferredId);
          return;
        }
        page.value = result;
        openId.value = result.items.find((item) => item.questionId === preferredId)?.questionId
          || result.items[0]?.questionId || "";
      } catch (error) {
        if (active && !current.signal.aborted)
          loadError.value = error instanceof Error ? error.message : "错题证据读取失败。";
      } finally {
        if (active && controller === current) loading.value = false;
      }
    }

    async function schedule(questionId: string) {
      if (pendingId.value) return;
      pendingId.value = questionId;
      actionId.value = questionId;
      actionError.value = "";
      try {
        await retestMistake(questionId);
        if (active) await load(page.value?.offset || 0, questionId);
      } catch (error) {
        if (active) {
          if (error.status === 409) await load(page.value?.offset || 0, questionId);
          actionError.value = error instanceof Error ? error.message : "复测安排失败。";
        }
      } finally {
        if (active) pendingId.value = "";
      }
    }

    async function generate(item: ReviewEvidence) {
      if (pendingId.value) return;
      pendingId.value = item.questionId;
      actionId.value = item.questionId;
      actionError.value = "";
      const current = new AbortController();
      draftController = current;
      try {
        const materialId = item.source?.excerpt ? item.source.materialId : undefined;
        const { questions } = await generatePracticeDrafts({
          courseId: props.courseId, knowledgeNodeId: props.nodeId, count: 1, materialId, variantOf: item.questionId,
        }, current.signal);
        if (!active) return;
        const draft = questions[0];
        if (!draft?.sourceEvidence || draft.knowledgeNodeId !== props.nodeId)
          throw new Error("没有生成带讲义原文的可用变式，请补充资料后重试。");
        draftError.value = "";
        draftReview.value = { questionId: item.questionId, draft };
      } catch (error) {
        if (active && !current.signal.aborted)
          actionError.value = error instanceof Error ? error.message : "变式草稿生成失败。";
      } finally {
        if (active) pendingId.value = "";
        draftController = null;
      }
    }

    function closeDraft() {
      if (!pendingId.value) draftReview.value = null;
    }

    async function approveDraft() {
      if (pendingId.value || !draftReview.value) return;
      const { questionId, draft } = draftReview.value;
      pendingId.value = questionId;
      draftError.value = "";
      try {
        await retestMistake(questionId, draft);
        if (!active) return;
        draftReview.value = null;
        await load(page.value?.offset || 0, questionId);
      } catch (error) {
        if (active) draftError.value = error instanceof Error ? error.message : "复测安排失败。";
      } finally {
        if (active) pendingId.value = "";
      }
    }

    function returnQuery(questionId: string) {
      return {
        evidenceNode: props.nodeId,
        evidenceQuestion: questionId,
        evidenceOffset: String(page.value?.offset || 0),
      };
    }

    onMounted(() => { void load(props.initialOffset, props.initialQuestion); });
    onBeforeUnmount(() => {
      active = false;
      controller?.abort();
      draftController?.abort();
    });

    return {
      page, loading, loadError, actionId, actionError, pendingId, openId, sourceLabels, retestLabels, schedule,
      draftReview, draftError, generate, closeDraft, approveDraft,
      retry: () => load(requestedOffset, openId.value),
      previous: () => load(Math.max(0, (page.value?.offset || 0) - (page.value?.limit || 5))),
      next: () => load((page.value?.offset || 0) + (page.value?.limit || 5)),
      formatDate: (value: string) => dateFormat.format(new Date(value)),
      sourceLocation(item: ReviewEvidence) {
        const target = studioSourceLocation(props.courseId, item.source);
        return { ...target, query: { ...target.query, ...returnQuery(item.questionId) } };
      },
      practiceLocation(item: ReviewEvidence) {
        return { path: "/app/practice", query: {
          course: props.courseId, task: item.retest?.taskId, question: item.retest?.questionId,
          ...returnQuery(item.questionId),
        } };
      },
    };
  },
});
</script>

<style scoped>
.review-evidence .panel-heading { margin-bottom: 3px; }
#review-evidence-title { scroll-margin-top: 72px; }
.evidence-node { margin-bottom: 13px; }
.evidence-feedback { margin-bottom: 0; }
.evidence-list { display: grid; gap: 8px; }
.evidence-entry {
  border: 1px solid theme("colors.panel-border");
  border-radius: theme("borderRadius.panel");
}
.evidence-toggle {
  @apply tw-flex tw-w-full tw-items-start tw-justify-between tw-gap-2 tw-text-left;
  padding: 10px 12px;
}
.evidence-toggle strong { display: block; overflow-wrap: anywhere; }
.evidence-toggle small { color: theme("colors.muted"); }
.evidence-expand { flex-shrink: 0; font-size: 16px; color: theme("colors.accent-cyan"); }
.evidence-detail { padding: 0 12px 12px; }
.evidence-detail p { margin-bottom: 5px; }
.evidence-step { border-top: 1px solid theme("colors.panel-border"); margin-top: 9px; padding-top: 9px; }
.evidence-step h3 { margin: 0 0 5px; font-size: 14px; }
.evidence-step blockquote {
  margin: 7px 0;
  padding: 6px 8px;
  border-left: 2px solid theme("colors.accent-cyan");
  background: theme("colors.surface-raised");
  overflow-wrap: anywhere;
  display: -webkit-box;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 4;
  overflow: hidden;
}
.evidence-step .text-button { white-space: normal; overflow-wrap: anywhere; }
.evidence-variant { overflow-wrap: anywhere; }
.evidence-action { margin-top: 7px; }
.evidence-pages { @apply tw-flex tw-justify-between tw-items-center; margin-top: 10px; }
.evidence-pages button:disabled { opacity: 0.4; }
</style>
