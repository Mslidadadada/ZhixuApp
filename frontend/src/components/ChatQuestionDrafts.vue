<template>
  <section class="chat-drafts" aria-label="可加入题库的练习题">
    <template v-if="drafts.length">
      <header class="draft-header">
        <strong>练习题 · {{ drafts.length }} 道单选</strong>
        <button v-if="remaining.length > 1" type="button" class="draft-button" :disabled="busy"
          @click="addQuestions(remaining)">
          全部加入题库
        </button>
      </header>
      <ol class="draft-list">
        <li v-for="(draft, index) in drafts" :key="index" class="draft-card">
          <h4>{{ index + 1 }}. {{ draft.title }}</h4>
          <ul>
            <li v-for="(option, i) in draft.options" :key="i">{{ letters[i] }}. {{ option }}</li>
          </ul>
          <details>
            <summary>答案与解析</summary>
            <div>{{ letters[draft.answer] }}. {{ draft.options[draft.answer] }}</div>
            <div>{{ draft.explanation }}</div>
          </details>
          <footer>
            <span>{{ draft.point }}</span>
            <button type="button" class="draft-button" :disabled="busy || !!processed[index]"
              @click="addQuestions([index])">
              {{ processed[index] || "加入题库" }}
            </button>
          </footer>
        </li>
      </ol>
    </template>
    <button v-else-if="canPrepare" class="draft-button" type="button" :disabled="busy" @click="prepare">
      {{ busy ? "正在整理…" : "整理成题库题目" }}
    </button>
    <div v-if="result" class="draft-feedback" role="status">
      {{ resultText }}
      <router-link :to="{ name: 'question-bank', params: { id: courseId } }">查看本课程题库</router-link>
    </div>
    <div v-if="error" class="draft-error" role="alert">{{ error }}</div>
  </section>
</template>

<script lang="ts">
import { createComponentRuntime } from "../utils/componentRuntime";
import { defineComponent, type PropType } from "vue";
import type { QuestionDraft, QuestionImportResult } from "../types/domain";
import { prepareChatQuestions } from "../services/platform";
import { importQuestions } from "../services/questions";

const runtime = createComponentRuntime<{
  prepareRequest: AbortController;
}>();

export default defineComponent({
  name: "ChatQuestionDrafts",
  props: {
    turnId: { type: String, required: true },
    courseId: { type: String, required: true },
    questions: { type: Array as PropType<QuestionDraft[]>, default: () => [] },
    canPrepare: Boolean,
  },
  data() {
    return {
      drafts: this.questions,
      letters: ["A", "B", "C", "D", "E", "F"],
      processed: {},
      busy: false,
      result: null as QuestionImportResult | null,
      error: "",
    };
  },
  computed: {
    remaining() {
      return this.drafts.map((_, index) => index).filter((index) => !this.processed[index]);
    },
    resultText() {
      const { imported, skipped } = this.result;
      if (!imported) return "题目已存在。";
      return "已加入 " + imported + " 道题" + (skipped ? "，跳过 " + skipped + " 道重复题。" : "。");
    },
  },
  beforeDestroy() {
    runtime(this).prepareRequest?.abort();
  },
  methods: {
    async prepare() {
      if (this.busy) return;
      this.busy = true;
      this.error = "";
      runtime(this).prepareRequest = new AbortController();
      try {
        const result = await prepareChatQuestions(this.turnId, runtime(this).prepareRequest.signal);
        if (!result.questions?.length) throw new Error("暂时没有可整理的单选题。");
        this.drafts = result.questions;
      } catch (error) {
        if (error.name !== "AbortError") this.error = error.message;
      } finally {
        runtime(this).prepareRequest = null;
        this.busy = false;
      }
    },
    async addQuestions(indices: number[]) {
      if (this.busy || !indices.length) return;
      this.busy = true;
      this.error = "";
      this.result = null;
      try {
        this.result = await importQuestions(this.courseId, {
          questions: indices.map((index) => this.drafts[index]),
          deduplicateSimilar: true,
        });
        const status = this.result.skipped === 0 ? "已加入" : this.result.imported === 0 ? "已存在" : "已处理";
        for (const index of indices) this.$set(this.processed, index, status);
      } catch (error) {
        this.error = error.message;
      } finally {
        this.busy = false;
      }
    },
  },
});
</script>

<style scoped>
.chat-drafts {
  @apply tw-grid;
  @apply tw-gap-[8px];
  margin: 10px 0;
  color: #cce4f3;
}
.draft-header,
.draft-card footer {
  @apply tw-flex tw-flex-wrap tw-items-center tw-justify-between;
  @apply tw-gap-[8px];
}
.draft-list,
.draft-card ul {
  @apply tw-grid;
  @apply tw-gap-[7px];
  padding: 0;
  margin: 0;
  list-style: none;
}
.draft-card {
  @apply tw-grid;
  @apply tw-gap-[8px];
  padding: 10px;
  border: 1px solid #29556e;
  @apply tw-rounded-[8px];
  background: #082236;
  overflow-wrap: anywhere;
  font-size: 13px;
}
.draft-card h4 {
  margin: 0;
  color: #f1f8ff;
}
.draft-card ul {
  padding-left: 5px;
  @apply tw-gap-[3px];
}
.draft-card details {
  color: #accde0;
}
.draft-card summary {
  color: #85dff3;
  @apply tw-cursor-pointer;
}
.draft-card footer span {
  color: #9ab8cc;
  font-size: 12px;
}
.draft-button {
  @apply tw-justify-self-start;
  padding: 5px 9px;
  border: 1px solid #3a839d;
  @apply tw-rounded-[6px];
  background: #103449;
  color: #b8efff;
  font-size: 12px;
}
.draft-button:hover:not(:disabled),
.draft-button:focus-visible {
  border-color: #79daef;
  color: #fff;
}
.draft-feedback {
  @apply tw-flex tw-flex-wrap;
  @apply tw-gap-[6px];
  font-size: 12px;
}
.draft-feedback a {
  color: #80e0f5;
  text-decoration: underline;
}
.draft-error {
  color: #ffb2ad;
  font-size: 12px;
}
</style>
