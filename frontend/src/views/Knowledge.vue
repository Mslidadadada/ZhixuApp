<template>
  <div>
    <header class="page-heading">
      <div>
        <h1>看清知识之间的关系</h1>
        <p>
          {{
            graph && graph.goal
              ? graph.goal
              : "选择课程，按照自己的学习任务设置知识点和先后关系。"
          }}
        </p>
      </div>
      <router-link :to="state.mode === 'demo' ? '/login' : graphEditorPath" class="button secondary">
        {{ currentCourse ? "配置课程星图" : "创建课程" }}
      </router-link>
    </header>
    <label v-if="state.courses.length" class="knowledge-course-choice">选择课程
      <select v-model="activeCourseId"
        aria-label="选择课程" class="input" @change="changeCourse">
        <option v-for="course in state.courses" :key="course.id" :value="course.id">
          {{ course.name }}
        </option>
      </select>
    </label>
    <p v-if="graphLoading" class="panel" role="status">正在读取课程星图…</p>
    <p v-else-if="graphError" class="error-message" role="alert">
      {{ graphError }}
      <button class="text-button" @click="prepareGraph">重新加载</button>
    </p>
    <div v-else-if="graph" class="content-with-aside">
      <section class="panel knowledge-panel">
        <div class="panel-heading">
          <h2>{{ graph.title }}</h2>
          <button v-if="selected" type="button" class="text-button" @click="showEvidence">查看错题证据卡</button>
          <span v-else class="muted small">点击节点探索</span>
        </div>
        <nav v-if="tracedNodes.length" class="trace-path" aria-label="错题回溯路径">
          <strong>错题回溯路径</strong>
          <ol>
            <li v-for="(node, index) in tracedNodes" :key="node.id">
              <button type="button" class="text-button" @click="selectNode(node.id)">{{ node.label }}</button>
              <small v-if="index === tracedNodes.length - 1">优先复习</small>
            </li>
          </ol>
        </nav>
        <GroupedKnowledgeGraph v-if="graph.groups.length" :graph="graph" :selected="selectedId"
          :trace-ids="tracedNodes.map(node => node.id)" @group="groupId = $event" @select="selectNode($event?.id || '')" />
        <p v-else class="muted">
          这门课程还没有知识点，点击「配置课程星图」即可手动添加。
        </p>
        <div class="knowledge-hint">
          <AppIcon name="info" :size="18" />连线从前置知识指向后续知识。任务完成情况不等于知识掌握评分。
        </div>
        <div class="knowledge-cards">
          <button v-for="n in nodes" :key="n.id" class="knowledge-card"
            :class="{ active: selected && selected.id === n.id }" @click="selectNode(n.id)">
            <AppIcon name="book" /><strong>{{ n.label }}</strong><span>{{ reviewLabel(n) }}</span>
          </button>
        </div>
      </section>
      <aside class="right-rail">
        <ReviewEvidenceCard v-if="selected" :key="graph.courseId + ':' + selected.id"
          :course-id="graph.courseId" :node-id="selected.id" :node-label="selected.label"
          :initial-question="initialEvidenceQuestion" :initial-offset="initialEvidenceOffset" />
        <section v-if="selected" class="panel">
          <span class="badge" :class="{ amber: selected.reviewStatus === 'needs_review' }">{{ reviewLabel(selected) }}</span>
          <h2 class="selected-node-title">{{ selected.label }}</h2>
          <p>
            {{
              selected.description || "这个知识点暂时没有说明，可先阅读相关课程资料。"
            }}
          </p>
          <div v-if="selected.taskId" class="knowledge-task">
            <strong>{{ selected.taskTitle }}</strong>
            <p>{{ selected.taskDone ? "关联任务已完成" : "关联任务待完成" }}</p>
            <router-link to="/app/plan" class="text-button">查看复习任务</router-link>
          </div>
          <div class="button-stack">
            <router-link :to="{ path: '/app/studio', query: { course: graph.courseId } }" class="button secondary">
              <AppIcon name="file" :size="18" />回看课程资料
            </router-link>
            <router-link :to="{ path: '/app/practice', query: { course: graph.courseId, node: selected.id } }" class="button primary">
              <AppIcon name="edit" :size="18" />开始巩固练习
            </router-link>
            <router-link v-if="currentCourse && currentCourse._remote" :to="{
              name: 'question-bank', params: { id: graph.courseId }, query: { node: selected.id },
            }" class="text-button">为本知识点配置题目</router-link>
          </div>
        </section>
        <section v-else class="panel">
          <h2>把理解连成线</h2>
          <p class="muted">
            先看定义，再读一个例子。遇到不清楚的地方，带着问题回到原文。
          </p>
          <router-link to="/app/plan" class="text-button">加入你的复习节奏
            <AppIcon name="arrow" :size="16" />
          </router-link>
        </section>
      </aside>
    </div>
    <section v-else class="panel empty-state">
      <h2>{{ currentCourse ? "为这门课程设置知识点" : "先添加你的课程" }}</h2>
      <p>课程资料和星图可以分步整理，不需要登录时一次配置完成。</p>
      <router-link :to="state.mode === 'demo' ? '/login' : graphEditorPath" class="button primary">{{ currentCourse ? "配置课程星图" : "创建课程" }}</router-link>
    </section>
  </div>
</template>
<script lang="ts">
import { defineComponent } from "vue";
import GroupedKnowledgeGraph from "../components/GroupedKnowledgeGraph.vue";
import ReviewEvidenceCard from "../components/ReviewEvidenceCard.vue";
import { state } from "../store";
import courseGraph from "../mixins/courseGraph";
const reviewLabels = {
  unpracticed: "未练习",
  needs_review: "待复习",
  retest_passed: "复测通过",
  practiced: "已练习",
};
export default defineComponent({
  name: "Knowledge",
  components: { GroupedKnowledgeGraph, ReviewEvidenceCard },
  mixins: [courseGraph],
  data() {
    const node = this.$route.query.node;
    return { state, selectedId: typeof node === "string" ? node : "", groupId: "" };
  },
  watch: {
    "$route.query.node"(node: string | string[] | undefined) {
      this.selectedId = typeof node === "string" ? node : "";
    },
  },
  computed: {
    tracedNodes() {
      const graph = this.graph;
      const raw = this.$route.query.trace;
      if (!graph || this.$route.query.course !== graph.courseId || typeof raw !== "string" || raw.length > 12000) return [];
      try {
        const ids = JSON.parse(raw);
        if (!Array.isArray(ids) || ids.length > graph.nodes.length || new Set(ids).size !== ids.length) return [];
        const byId = new Map(graph.nodes.map((node, index) => [node.id, index]));
        const positions = ids.map(id => byId.get(id));
        if (positions.some(index => index === undefined)) return [];
        if (positions.some((to, index) => index + 1 < positions.length &&
          !graph.edges.some(([source, target]) => source === positions[index + 1] && target === to))) return [];
        return positions.map(index => graph.nodes[index]);
      } catch {
        return [];
      }
    },
    initialEvidenceQuestion(): string {
      const query = this.$route.query;
      return query.node === this.selectedId && typeof query.evidenceQuestion === "string"
        ? query.evidenceQuestion : "";
    },
    initialEvidenceOffset(): number {
      const value = this.$route.query.evidenceOffset;
      if (!this.initialEvidenceQuestion || typeof value !== "string" || !/^\d{1,6}$/.test(value)) return 0;
      const offset = Number(value);
      return offset % 5 === 0 ? offset : 0;
    },
    nodes() {
      return (this.graph?.nodes || []).filter(
        (node) => node.groupId === this.groupId,
      );
    },
    selected() {
      return (
        (this.graph?.nodes || []).find((node) => node.id === this.selectedId) ||
        null
      );
    },
  },
  methods: {
    showEvidence() {
      const heading = this.$el.querySelector<HTMLElement>("#review-evidence-title");
      heading?.focus({ preventScroll: true });
      heading?.scrollIntoView({ block: "start" });
    },
    selectNode(id: string) {
      this.selectedId = id;
      if (!id || !this.graph || this.$route.query.node === id) return;
      void this.$router.replace({
        path: "/app/knowledge", query: { course: this.graph.courseId, node: id, trace: this.$route.query.trace },
      }).catch(() => {});
    },
    reviewLabel(node) {
      return reviewLabels[node.reviewStatus] || reviewLabels.unpracticed;
    },
  },
});
</script>

<style scoped>
.trace-path { @apply tw-my-3 tw-border-l-2 tw-border-amber-300 tw-bg-surface-raised tw-px-3 tw-py-2; }
.trace-path ol { @apply tw-mb-0 tw-mt-1 tw-flex tw-list-none tw-flex-wrap tw-gap-x-4 tw-gap-y-1 tw-p-0; }
.trace-path li { @apply tw-inline-flex tw-items-baseline tw-gap-2; }
.trace-path li + li::before { content: "→"; color: #f3c782; }
.trace-path small { color: #f3c782; }
/* 本组件的布局、状态、动效与响应式样式。 */
.knowledge-course-choice {
  @apply tw-flex tw-items-center;
  @apply tw-gap-[14px];
  margin-bottom: 20px;
  color: theme('colors.muted');
}
.knowledge-course-choice select {
  @apply tw-w-auto;
  max-width: 75%;
  background: theme('colors.canvas');
  color: theme('colors.ink');
}
.knowledge-task {
  padding: 16px 0;
  margin-bottom: 16px;
  border-top: 1px solid theme('colors.panel-border');
  color: theme('colors.notice-amber');
}
.knowledge-task p {
  font-size: 12px;
  color: theme('colors.muted');
}
.knowledge-panel {
  padding: 24px;
}
.knowledge-panel > .knowledge-graph {
  margin-top: 40px;
  margin-bottom: 30px;
}
.knowledge-hint {
  color: #7aa5c5;
  font-size: 12px;
  @apply tw-flex tw-items-center;
  @apply tw-gap-[10px];
  padding: 15px 0;
  border-top: 1px solid #204057;
}
.knowledge-cards {
  @apply tw-grid;
  grid-template-columns: repeat(3, 1fr);
  @apply tw-gap-[12px];
  margin-top: 20px;
}
.knowledge-card {
  border: 1px solid #244b65;
  background: #0b243a;
  @apply tw-rounded-[6px];
  padding: 20px 10px;
  @apply tw-text-left;
}
.knowledge-card .app-icon {
  @apply tw-block;
  margin-bottom: 10px;
  color: #4aace9;
}
.knowledge-card strong {
  font-size: 14px;
  @apply tw-block;
}
.knowledge-card span {
  @apply tw-block;
  font-size: 11px;
  color: #78a4c4;
  margin-top: 7px;
}
.knowledge-card.active {
  border-color: #edb859;
  background: #3d301f35;
}
.knowledge-card.active .app-icon {
  color: theme('colors.notice-amber');
}
.selected-node-title {
  margin: 18px 0;
  font-size: 25px;
}
@media (max-width: 767px) {
  .knowledge-panel > .knowledge-graph {
    margin: 15px 0;
  }
  .knowledge-cards {
    grid-template-columns: repeat(2, 1fr);
    @apply tw-gap-[10px];
  }
  .knowledge-hint {
    font-size: 11px;
  }
  .knowledge-panel {
    padding: 18px 15px;
  }
}
</style>
