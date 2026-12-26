<template>
  <section class="decision-note" aria-label="错题归因">
    <strong>{{ decision.mode === "prerequisite" ? "先补前置知识点" : "先复习当前知识点" }}</strong>
    <p v-if="decision.path.length > 1" class="small muted">
      {{ decision.path.map(node => node.label).join(" ←复习前置← ") }}
    </p>
    <p>{{ decision.reason }}</p>
    <div class="decision-links">
      <router-link :to="graphLocation" class="text-button">{{ decision.path.length > 1 ? "查看星图回溯路径" : "查看星图知识点" }}</router-link>
      <router-link v-if="decision.taskId" :to="{ path: '/app/plan', query: { filter: 'all', task: decision.taskId } }" class="text-button">
        {{ decision.planStatus === "scheduled" ? "查看已加入的复习任务" : "查看关联复习任务" }}
      </router-link>
      <small v-else class="muted">复习计划已满，可先从星图复习。</small>
    </div>
  </section>
</template>

<script lang="ts">
import { defineComponent, type PropType } from "vue";
import type { ReviewDecision } from "../types/domain";

export default defineComponent({
  name: "ReviewDecisionNote",
  props: {
    courseId: { type: String, required: true },
    decision: { type: Object as PropType<ReviewDecision>, required: true },
  },
  computed: {
    graphLocation() {
      return { path: "/app/knowledge", query: {
        course: this.courseId, node: this.decision.path[0]?.id || "",
        trace: JSON.stringify(this.decision.path.map(node => node.id)),
      } };
    },
  },
});
</script>

<style scoped>
.decision-note { @apply tw-my-3 tw-border-l-2 tw-border-amber-300 tw-bg-surface-raised tw-px-3 tw-py-2; overflow-wrap: anywhere; }
.decision-note strong { @apply tw-text-amber-200; }
.decision-note p { @apply tw-my-2; }
.decision-links { @apply tw-flex tw-flex-wrap tw-items-center tw-gap-x-4 tw-gap-y-1; }
</style>
