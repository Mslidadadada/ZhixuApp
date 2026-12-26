<template>
  <div class="product-demo" :data-demo="step">
    <div class="demo-topbar">
      <span class="window-dots" aria-hidden="true"><i /><i /><i /></span><span>知序 / 线性代数</span>
      <span class="demo-badge">交互示例</span>
    </div>
    <transition name="demo-content" :css="!reduced" @before-enter="activatePanel" @before-leave="deactivatePanel">
      <div :key="step" class="demo-content" :data-demo-step="step">
        <transition name="guide-open" :css="!reduced" appear>
          <aside v-if="guide" class="demo-guide" :class="{ 'guide-motion': !reduced }" aria-label="操作引导">
            <div class="demo-guide-top">
              <span class="demo-guide-status">已完成 {{ guideCount }} / {{ guide.length }}</span>
              <button type="button" @click="$emit('exit-guide')">退出引导</button>
            </div>
            <div class="demo-guide-meter" aria-hidden="true">
              <i v-for="(done, index) in guide" :key="index" :class="{ done }" />
            </div>
            <p>{{ guideCount === guide.length ? "你已走完示例学习流程" : guideHint }}</p>
            <transition name="guide-complete" :css="!reduced">
              <button v-if="guideCount === guide.length" type="button" class="guide-workspace"
                @click="$emit('enter-workspace')">用自己的课程试试 <AppIcon name="arrow" :size="15" /></button>
            </transition>
          </aside>
        </transition>
        <template v-if="step === 0">
          <div class="demo-heading">
            <AppIcon name="file" :size="21" />
            <h3 tabindex="-1">课程资料</h3>
            <span>已归档</span>
          </div>
          <div class="demo-document">
            <aside>
              <span class="document-folder">
                <AppIcon name="book" :size="16" />线性代数
              </span>
              <button type="button" class="document-file" :class="{ active: isLecture }"
                :aria-pressed="isLecture ? 'true' : 'false'" @click="focusSource(); $emit('guide-action', 0)">
                <b>PDF</b><span>第三章讲义<small>矩阵与线性变换</small></span>
              </button>
              <button type="button" class="document-file" :class="{ active: !isLecture }"
                :aria-pressed="!isLecture ? 'true' : 'false'" @click="showNotes(); $emit('guide-action', 0)">
                <b>MD</b><span>课堂笔记<small>阅读时记下的问题</small></span>
              </button>
            </aside>
            <article class="demo-paper">
              <span>线性代数 / {{ isLecture ? '第三章' : '课堂笔记' }}</span>
              <h4 v-if="isLecture">变换中的<br />不变方向</h4>
              <h4 v-else>这个方向<br />发生了什么</h4>
              <p>{{ isLecture ? '先从一个向量出发，观察矩阵怎样改变它。' : '把定义代入一个具体例子，检查方向与倍数。' }}</p>
              <div class="paper-matrix">A v = λ v</div>
              <p v-if="isLecture" class="paper-highlight" :class="{ 'source-marked': sourceMarked }"
                tabindex="-1">{{ sourceText }}</p>
              <p v-else class="paper-highlight">当 Av = 3v 且 v ≠ 0 时，向量被拉长为原来的三倍，方向保持不变。</p>
              <div class="paper-lines"><i /><i /><i /></div>
              <small>{{ isLecture ? '课程讲义 · 示例片段' : '课堂笔记 · 示例记录' }}</small>
            </article>
          </div>
        </template>
        <template v-else-if="step === 1">
          <div class="demo-heading">
            <AppIcon name="graph" :size="21" />
            <h3 tabindex="-1">我的知识连接</h3>
            <span>手动配置</span>
          </div>
          <div class="demo-graph">
            <KnowledgeGraph title="课程星图交互示例" :nodes="nodes" :edges="edges" :selected="selected"
              @select="$emit('select-node', $event.id); $emit('guide-action', 1)" />
            <div class="demo-node-detail">
              <span>{{ selectedNode.label }}</span>
              <p>{{ selectedNode.description }}</p>
            </div>
          </div>
          <p class="demo-subnote">
            由你添加知识点、连接先后关系，可选关联复习任务。
          </p>
        </template>
        <template v-else-if="step === 2">
          <div class="demo-heading">
            <AppIcon name="spark" :size="21" />
            <h3 tabindex="-1">带着问题阅读</h3>
            <span>资料答疑</span>
          </div>
          <div class="demo-chat">
            <div class="chat-source">
              <AppIcon name="file" :size="19" /><span>第三章讲义.pdf</span><small>阅读中的原文</small>
              <blockquote>{{ sourceText }}</blockquote>
            </div>
            <div class="demo-question">
              <span>我的问题</span>
              <p>特征向量为什么是一个特别的方向？</p>
            </div>
            <button v-if="!answered" class="demo-action" @click="showAnswer">
              查看示例回答
              <AppIcon name="arrow" :size="17" />
            </button>
            <div v-else class="demo-answer" aria-live="polite">
              <span>
                <AppIcon name="spark" :size="17" />结合原文理解
              </span>
              <p>
                矩阵 A 作用后，向量 v 只变成原来的 λ
                倍，仍然在同一条直线上。这就是这个方向的特别之处。
              </p>
              <button type="button" class="answer-citation" @click="$emit('guide-action', 2); $emit('source')">
                <AppIcon name="file" :size="14" />查看原文 · 第三章
                <AppIcon name="arrow" :size="14" />
              </button>
            </div>
          </div>
        </template>
        <template v-else>
          <div class="demo-heading">
            <AppIcon name="edit" :size="21" />
            <h3 tabindex="-1">用一道题，验证理解</h3>
            <span>单选题</span>
          </div>
          <div class="demo-practice">
            <span class="question-kicker">特征值与特征向量</span>
            <h4>若 Av = 3v，v ≠ 0，<br />那么 v 是什么？</h4>
            <div class="demo-options">
              <button v-for="(option, i) in options" :key="i" :aria-label="option" :class="{
                chosen: choice === i,
                correct: choice === i && i === 0,
              }" :aria-pressed="choice === i ? 'true' : 'false'" @click="choice = i">
                <b>{{ "ABC"[i] }}</b>{{ option
                }}
                <AppIcon v-if="choice === i && i === 0" name="check" :size="17" />
              </button>
            </div>
            <div v-if="choice !== null" class="practice-feedback" aria-live="polite">
              <strong>{{
                choice === 0 ? "理解得很准确" : "再对照一下定义"
              }}</strong>
              <p>Av = 3v 符合特征向量的定义，其中对应的特征值为 3。</p>
              <button v-if="!planned" class="demo-action" @click="addPlan">
                加入示例复习计划
                <AppIcon name="calendar" :size="16" />
              </button><span v-else class="planned" tabindex="-1">
                <AppIcon name="check" :size="16" />示例复习已安排
              </span>
            </div>
            <p v-else class="demo-subnote">点击一个选项，试试你的理解。</p>
          </div>
        </template>
        <button v-if="step < nextLabels.length" type="button" class="demo-next" @click="$emit('advance', step + 1)">
          <small>下一步</small>{{ nextLabels[step] }}<AppIcon name="arrow" :size="16" />
        </button>
      </div>
    </transition>
    <div class="demo-footer">
      <span><i />{{
        step === 0
          ? "资料保存到课程"
          : step === 1
            ? "知识关系由你设定"
            : step === 2
              ? "回答结合资料引用"
              : "练习连接下一次复习"
      }}</span><small>示例操作不会保存到账号</small>
    </div>
  </div>
</template>
<script lang="ts">
import { defineComponent } from "vue";
import KnowledgeGraph from "../KnowledgeGraph.vue";
import { productNodes, productEdges } from "../../data/productDemo";
import { motionAllowed } from "../../utils/motion";
export default defineComponent({
  name: "ProductDemo",
  components: { KnowledgeGraph },
  props: {
    step: { type: Number, default: 0 },
    selected: { type: String, default: "product-eigen" },
    guide: { type: Array, default: null },
    contained: Boolean,
  },
  data: () => ({
    nodes: productNodes,
    edges: productEdges,
    documentKey: "lecture",
    sourceMarked: false,
    sourceText: "当 v ≠ 0 且 Av = λv 时，v 是矩阵 A 的特征向量，λ 是对应的特征值。",
    nextLabels: ["看知识关系", "带着问题读", "试一道练习"],
    answered: false,
    choice: null,
    planned: false,
    options: ["对应特征值 3 的特征向量", "矩阵 A 的逆矩阵", "零向量"],
  }),
  computed: {
    isLecture() {
      return this.documentKey === "lecture";
    },
    selectedNode() {
      return this.nodes.find((n) => n.id === this.selected) || this.nodes[0];
    },
    reduced() {
      return !motionAllowed();
    },
    guideCount() {
      return this.guide.filter(Boolean).length;
    },
    guideHint() {
      const hints = [
        ["点选讲义或课堂笔记，看看课程资料。", "资料已打开，可以接着看知识关系。"],
        ["点一个星图节点，看看知识点的说明。", "已查看知识点，接下来带着问题阅读。"],
        [this.answered ? "点「查看原文」，回到引用段落。" : "打开示例回答，找找它引用了哪段讲义。", "已定位引用段落。"],
        [this.choice === null ? "选一个答案，看看解析，再把这题加入复习。" : "点击「加入示例复习计划」，留到下次复习。", "已安排示例复习。"],
      ];
      return hints[this.step][Number(this.guide[this.step])];
    },
  },
  methods: {
    activatePanel(panel) {
      panel.removeAttribute("inert");
    },
    deactivatePanel(panel) {
      panel.setAttribute("inert", "");
    },
    focusHeading() {
      this.$el.querySelector<HTMLElement>(`[data-demo-step="${this.step}"]:not([inert]) h3`)?.focus({ preventScroll: true });
    },
    showAnswer() {
      this.answered = true;
      if (!this.guide) return;
      this.$nextTick(() => {
        const citation = this.$el.querySelector(".demo-content:not([inert]) .answer-citation");
        if (citation) this.reveal(citation);
      });
    },
    addPlan() {
      this.planned = true;
      this.$emit("guide-action", 3);
      if (!this.guide) return;
      this.$nextTick(() => {
        const finish = this.$el.querySelector(".demo-content:not([inert]) .guide-workspace");
        if (finish) this.reveal(finish);
        else this.$el.querySelector<HTMLElement>(".planned")?.focus({ preventScroll: true });
      });
    },
    focusSource() {
      this.documentKey = "lecture";
      this.sourceMarked = true;
      this.$nextTick(() => {
        if (this.step !== 0 || this._isDestroyed) return;
        const passage = this.$el.querySelector('[data-demo-step="0"]:not([inert]) .paper-highlight');
        if (passage) this.reveal(passage);
      });
    },
    reveal(target) {
      const behavior = this.reduced ? "auto" : "smooth";
      target.focus({ preventScroll: true });
      if (!this.contained) {
        target.scrollIntoView({ block: "nearest", behavior });
        return;
      }
      // 桌面只滚动演示窗口，避免带动页面滚动并触发其它章节。
      const panel = target.closest(".demo-content");
      const bounds = target.getBoundingClientRect();
      const top = panel.scrollTop + bounds.top - panel.getBoundingClientRect().top;
      panel.scrollTo({ top: top - (panel.clientHeight - bounds.height) / 2, behavior });
    },
    showNotes() {
      this.documentKey = "notes";
      this.sourceMarked = false;
    },
  },
});
</script>
<style scoped>
/* 产品示例的资料、答疑和练习共用舞台，状态只保存在页面中。 */
.product-demo {
  @apply tw-grid;
  grid-template-columns: minmax(0, 1fr);
  background: #081e30;
  border: 1px solid #21465e;
  @apply tw-rounded-[13px];
  @apply tw-overflow-hidden;
  box-shadow: 0 30px 90px #0003;
  color: #d1e0ec;
}
.demo-topbar {
  grid-row: 1;
  padding: 16px 20px;
  border-bottom: 1px solid #1e3d52;
  @apply tw-flex tw-items-center;
  @apply tw-gap-[15px];
  font-size: 10px;
  color: #7b9eb7;
  background: #0b263a;
}
.window-dots {
  @apply tw-flex;
  @apply tw-gap-[5px];
}
.window-dots i {
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background: #34586e;
}
.window-dots i:first-child {
  background: #4c7e8d;
}
.demo-badge {
  margin-left: auto;
  font-size: 9px;
  padding: 2px 7px;
  border: 1px solid #315466;
  @apply tw-rounded-[3px];
  color: #7ccada;
}
.demo-content {
  grid-row: 2;
  grid-column: 1;
  @apply tw-min-w-0;
  min-height: 400px;
  padding: 26px;
}
.demo-guide {
  margin-bottom: 22px;
  padding: 10px 12px 12px;
  border-left: 2px solid theme('colors.accent-cyan');
  background: #102f43;
  color: #d8eef8;
  font-size: 13px;
}
.demo-guide p {
  margin: 9px 0 0;
  line-height: 1.55;
}
.demo-guide-top {
  @apply tw-flex tw-items-center tw-justify-between;
  @apply tw-gap-[12px];
}
.demo-guide-top button {
  min-height: 44px;
  padding: 0 5px;
  color: #b2d2e5;
  font-size: 12px;
}
.demo-guide-top button:hover,
.demo-guide-top button:focus-visible {
  text-decoration: underline;
}
.demo-guide-status {
  color: #8ce1f4;
  font-variant-numeric: tabular-nums;
}
.demo-guide-meter {
  @apply tw-grid;
  grid-template-columns: repeat(4, 1fr);
  @apply tw-gap-[5px];
}
.demo-guide-meter i {
  height: 3px;
  background: #35576a;
}
.demo-guide-meter i::after {
  content: "";
  @apply tw-block tw-h-full;
  background: theme('colors.accent-cyan');
  transform: scaleX(0);
  transform-origin: left center;
  transition-property: none;
}
.demo-guide-meter i.done::after {
  transform: scaleX(1);
}
.guide-motion .demo-guide-meter i::after {
  transition: transform 260ms ease-out;
}
.guide-workspace {
  @apply tw-inline-flex tw-items-center;
  min-height: 44px;
  @apply tw-gap-[8px];
  color: #8ce1f4;
}
.guide-workspace:hover,
.guide-workspace:focus-visible {
  text-decoration: underline;
}
.guide-motion .guide-workspace .app-icon {
  transition: transform 180ms ease-out;
}
.guide-motion .guide-workspace:hover .app-icon,
.guide-motion .guide-workspace:focus-visible .app-icon {
  transform: translateX(3px);
}
.guide-motion .guide-workspace:active .app-icon {
  transform: translateX(1px);
}
.guide-open-enter-active {
  animation: guide-enter 240ms ease-out;
}
.guide-complete-enter-active {
  animation: guide-finish 280ms ease-out;
}
@keyframes guide-enter {
  from {
    opacity: 0;
    transform: translateX(-6px);
  }
  to {
    opacity: 1;
    transform: translateX(0);
  }
}
@keyframes guide-finish {
  from {
    opacity: 0;
    transform: translateY(4px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}
.demo-heading {
  @apply tw-flex tw-items-center;
  @apply tw-gap-[11px];
  margin-bottom: 24px;
  color: theme('colors.accent-cyan');
}
.demo-heading h3 {
  font-size: 16px;
  @apply tw-font-medium;
  color: #d8e9f4;
  margin: 0;
}
.demo-heading span {
  font-size: 9px;
  margin-left: auto;
  padding: 3px 7px;
  background: #143a48;
  color: #80c6c3;
  @apply tw-rounded-[3px];
}
.demo-document {
  @apply tw-grid;
  grid-template-columns: 140px 1fr;
  @apply tw-gap-[20px];
}
.demo-document aside {
  padding-top: 8px;
}
.document-folder {
  @apply tw-flex;
  @apply tw-gap-[7px];
  @apply tw-items-center;
  color: #94bbd1;
  font-size: 11px;
  margin-bottom: 16px;
}
.document-file {
  @apply tw-flex tw-w-full;
  @apply tw-gap-[8px];
  @apply tw-items-center;
  font-size: 10px;
  padding: 13px 6px;
  @apply tw-rounded-[5px];
  color: #7097ad;
  margin: 5px 0;
  @apply tw-text-left;
}
.document-file:hover,
.document-file:focus-visible {
  background: #102f43;
  color: #d2e5f0;
}
.document-file.active {
  background: #12344a;
  color: #d2e5f0;
}
.document-file b {
  font-size: 8px;
  color: #58cce9;
  border: 1px solid #356a7d;
  padding: 5px 3px;
  @apply tw-font-medium;
}
.document-file small {
  @apply tw-block;
  font-size: 8px;
  color: #6b9ab3;
  margin-top: 3px;
}
.demo-paper {
  background: #e9f0f3;
  color: #244254;
  padding: 25px 25px 18px;
  min-height: 320px;
  box-shadow: 0 10px 22px #0002;
  @apply tw-rounded-[3px];
}
.demo-paper > span {
  font-size: 8px;
  color: #6b8897;
  letter-spacing: 1px;
}
.demo-paper h4 {
  font-size: 25px;
  line-height: 1.35;
  @apply tw-font-medium;
  margin: 17px 0;
}
.demo-paper p {
  font-size: 9px;
  line-height: 1.9;
  color: #6b828c;
}
.demo-paper small {
  font-size: 8px;
  color: #899ba3;
}
.paper-matrix {
  font-family: Georgia, serif;
  font-size: 26px;
  color: #1a6a82;
  letter-spacing: 4px;
  margin: 15px 0;
}
.paper-highlight {
  background: #d4e7e9;
  padding: 9px;
  border-left: 2px solid #4ba2b8;
}
.paper-highlight.source-marked {
  background: #ffe7a8;
  border-color: #a76c21;
  color: #433416;
}
.paper-highlight:focus {
  outline: 2px solid #a76c21;
  outline-offset: 2px;
}
.paper-lines {
  margin-bottom: 18px;
}
.paper-lines i {
  @apply tw-block;
  height: 3px;
  background: #d3dfe4;
  @apply tw-w-full;
  margin: 6px 0;
}
.paper-lines i:last-child {
  width: 70%;
}
.demo-graph {
  padding-top: 15px;
}
.demo-graph ::v-deep .graph-legend {
  font-size: 8px;
}
.demo-graph ::v-deep .knowledge-graph > svg {
  min-height: 175px;
}
.demo-node-detail {
  border-left: 1px solid #58bbd2;
  padding-left: 14px;
  margin-top: 12px;
}
.demo-node-detail span {
  font-size: 13px;
  color: #d9e7ef;
}
.demo-node-detail p {
  font-size: 11px;
  color: #80a9bf;
  margin: 5px 0;
}
.demo-subnote {
  font-size: 10px;
  line-height: 1.8;
  color: #7197ae;
  margin: 20px 0 0;
}
.demo-chat {
  font-size: 12px;
}
.chat-source {
  background: #0d2a3f;
  border: 1px solid #21485f;
  padding: 14px;
  @apply tw-rounded-[6px] tw-flex tw-items-center;
  @apply tw-gap-[8px];
  @apply tw-flex-wrap;
  color: #8acbdf;
}
.chat-source small {
  margin-left: auto;
  font-size: 9px;
  color: #638da6;
}
.chat-source blockquote {
  @apply tw-w-full;
  margin: 7px 0 0;
  border-left: 2px solid #3a8da5;
  padding-left: 12px;
  color: #a9c7d8;
  font-size: 11px;
  line-height: 1.9;
}
.demo-question {
  padding: 16px 0;
}
.demo-question span {
  font-size: 9px;
  color: #7098ae;
}
.demo-question p {
  font-size: 13px;
  color: #ccdde7;
  margin: 6px 0 0;
}
.demo-action {
  @apply tw-inline-flex tw-items-center tw-justify-between;
  @apply tw-gap-[25px];
  border-bottom: 1px solid #2e6a7e;
  padding: 7px 0;
  color: #74d6ec;
  font-size: 11px;
}
.demo-answer {
  padding: 16px;
  background: #0b2b3d;
  @apply tw-rounded-[5px];
  border: 1px solid #1a4a5c;
}
.demo-answer > span {
  @apply tw-flex tw-items-center;
  @apply tw-gap-[6px];
  color: #60c6df;
  font-size: 10px;
}
.demo-answer p {
  font-size: 11px;
  line-height: 2;
  color: #b3d0df;
  margin: 9px 0;
}
.answer-citation {
  @apply tw-flex;
  @apply tw-gap-[6px];
  @apply tw-items-center;
  border-top: 1px solid #224655;
  padding-top: 10px;
  font-size: 9px;
  color: #78a8bc;
  padding-inline: 0;
  min-height: 36px;
}
.answer-citation:hover,
.answer-citation:focus-visible {
  color: #c2efff;
}
.question-kicker {
  font-size: 9px;
  color: #6998b0;
}
.demo-practice h4 {
  font-size: 22px;
  line-height: 1.6;
  @apply tw-font-medium;
  color: #d7e8f3;
  margin: 10px 0 20px;
}
.demo-options {
  @apply tw-grid;
  @apply tw-gap-[9px];
}
.demo-options button {
  @apply tw-flex tw-items-center;
  @apply tw-gap-[11px];
  @apply tw-w-full;
  padding: 12px;
  background: #0c293e;
  border: 1px solid #24465a;
  @apply tw-rounded-[5px] tw-text-left;
  font-size: 11px;
}
.demo-options button b {
  @apply tw-grid tw-place-items-center;
  width: 23px;
  height: 23px;
  border: 1px solid #345b6d;
  color: #8eb2c5;
  font-size: 10px;
  @apply tw-font-normal tw-rounded-[3px] tw-shrink-0;
}
.demo-options button .app-icon {
  margin-left: auto;
}
.demo-options button.chosen {
  border-color: theme('colors.notice-amber');
}
.demo-options button.correct {
  border-color: #3b9f9d;
  color: #a5dfd1;
  background: #103a42;
}
.practice-feedback {
  margin-top: 18px;
}
.practice-feedback strong {
  font-size: 12px;
  color: #8fd9c7;
  @apply tw-font-medium;
}
.practice-feedback p {
  font-size: 10px;
  color: #7dabbf;
  margin: 7px 0;
}
.planned {
  @apply tw-flex;
  @apply tw-gap-[7px];
  @apply tw-items-center;
  font-size: 11px;
  color: #8fd9c7;
  margin-top: 12px;
}
.demo-footer {
  grid-row: 3;
  border-top: 1px solid #1c3c50;
  padding: 14px 20px;
  @apply tw-flex;
  @apply tw-gap-[10px];
  @apply tw-justify-between tw-items-center;
  font-size: 9px;
  color: #6d97af;
}
.demo-footer span {
  @apply tw-flex tw-items-center;
  @apply tw-gap-[7px];
}
.demo-footer i {
  height: 4px;
  width: 4px;
  border-radius: 50%;
  background: #43aeb7;
}
.demo-footer small {
  font-size: 8px;
  color: #4d7b94;
}
.demo-next {
  @apply tw-flex tw-items-center;
  @apply tw-gap-[9px];
  @apply tw-w-full;
  min-height: 44px;
  margin-top: 18px;
  padding: 8px 12px;
  border: 1px solid #23536d;
  @apply tw-rounded-[6px];
  background: #0e2b40;
  color: #d8effa;
  font-size: 12px;
  @apply tw-text-left;
}
.demo-next small {
  color: #8ab5c9;
  font-size: 10px;
}
.demo-next .app-icon {
  margin-left: auto;
  color: theme('colors.accent-cyan');
}
.demo-next:hover,
.demo-next:focus-visible {
  background: #163b52;
}
.demo-content-enter-active,
.demo-content-leave-active {
  transition: opacity 0.22s, transform 0.22s;
}
.demo-content-enter-active {
  z-index: 1;
}
.demo-content-leave-active {
  @apply tw-pointer-events-none;
}
.demo-content-enter {
  opacity: 0;
  transform: translateY(9px);
}
.demo-content-leave-to {
  opacity: 0;
  transform: translateY(-7px);
}
@media (max-width: 767px) {
  .demo-topbar {
    padding: 13px;
    @apply tw-gap-[9px];
    font-size: 9px;
  }
  .demo-content {
    padding: 18px;
    @apply tw-min-h-0;
  }
  .demo-heading {
    margin-bottom: 19px;
  }
  .demo-heading h3 {
    font-size: 14px;
  }
  .demo-document {
    grid-template-columns: 1fr;
  }
  .demo-document aside {
    @apply tw-flex;
    @apply tw-gap-[6px];
    padding-top: 0;
  }
  .demo-document .document-folder {
    @apply tw-hidden;
  }
  .demo-document .document-file {
    @apply tw-min-w-0;
    min-height: 44px;
    margin: 0;
  }
  .demo-document .document-file small {
    @apply tw-hidden;
  }
  .demo-paper {
    padding: 22px;
    min-height: 280px;
  }
  .demo-footer {
    padding: 12px;
    @apply tw-flex-wrap;
    @apply tw-gap-[5px];
  }
  .demo-practice h4 {
    font-size: 20px;
  }
  .demo-options button {
    font-size: 10px;
    padding: 10px 8px;
    @apply tw-gap-[8px];
  }
  .demo-graph::v-deep .knowledge-graph > svg {
    min-height: 150px;
  }
  .chat-source small {
    @apply tw-w-full;
    margin-left: 27px;
  }
}
</style>
