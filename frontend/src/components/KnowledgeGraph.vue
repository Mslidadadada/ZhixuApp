<template>
  <div class="knowledge-graph" :data-phase="phase" :class="{ 'motion-static': motionReduced }">
    <svg :viewBox="'0 0 ' + canvasWidth + ' 300'" role="group" :aria-label="title">
      <defs>
        <filter :id="glowId" x="-100%" y="-100%" width="300%" height="300%">
          <feGaussianBlur stdDeviation="4" />
        </filter>
        <marker :id="glowId + '-arrow'" viewBox="0 0 10 10" refX="15" refY="5" markerWidth="8" markerHeight="8"
          orient="auto">
          <path d="M 0 1 L 9 5 L 0 9" fill="none" stroke="#55c5ed" stroke-width="1.5" />
        </marker>
      </defs>
      <path v-for="(edge, i) in validEdges" :key="i" class="graph-link" :class="{ 'is-active': touchesSelection(edge) }"
        :d="line(edge)" stroke="#207fc0" fill="none" stroke-width="1.6" :marker-end="phase === 'flowing' || phase === 'static'
            ? 'url(#' + glowId + '-arrow)'
            : null
          " />
      <g class="graph-flow" aria-hidden="true" pointer-events="none">
        <g v-for="(edge, i) in flowEdges" :key="i" class="graph-packet"
          :class="{ 'is-active': touchesSelection(edge) }">
          <circle r="7" class="packet-halo" :filter="'url(#' + glowId + ')'" />
          <circle r="2.6" class="packet-core" />
        </g>
      </g>
      <!-- 光圈与知识节点是 SVG 同级元素，key 必须使用不同前缀。 -->
      <g v-if="selectedNode" :key="'selection-' + selectedNode.id" class="selection-ripples"
        :transform="'translate(' + selectedNode.x + ' ' + selectedNode.y + ')'" aria-hidden="true"
        pointer-events="none">
        <circle v-for="wave in 2" :key="wave" class="selection-wave" r="15" fill="none" stroke="#ffc777"
          vector-effect="non-scaling-stroke" />
        <circle class="selection-aura" r="24" fill="#ffc777" opacity=".06" />
      </g>
      <g v-for="node in projectedNodes" :key="'node-' + node.id" class="graph-node"
        :class="{ 'is-selected': activeSelected === node.id }" role="button" tabindex="0" :aria-label="node.label"
        :aria-pressed="activeSelected === node.id ? 'true' : 'false'" @click="choose(node)"
        @keydown.enter.prevent="choose(node)" @keydown.space.prevent="choose(node)">
        <title>{{ node.label }}</title>
        <!-- 扩大点击区域，包含文字与光点之间的空隙，键盘交互仍由外层节点负责。 -->
        <circle class="node-hit" :cx="node.x" :cy="node.y" r="26" fill="transparent" pointer-events="all" />
        <circle :cx="node.x" :cy="node.y" :r="activeSelected === node.id ? 19 : 13"
          :fill="activeSelected === node.id ? '#ffbd57' : '#00bffa'" opacity=".45" :filter="'url(#' + glowId + ')'" />
        <circle :cx="node.x" :cy="node.y" :r="activeSelected === node.id ? 8 : 6"
          :fill="activeSelected === node.id ? '#ffe6a9' : '#94eeff'" />
        <circle :cx="node.x" :cy="node.y" :r="activeSelected === node.id ? 17 : 12"
          :stroke="activeSelected === node.id ? '#ffc777' : '#32bcff'" fill="none" />
        <text :x="node.x" :y="node.y + 32" text-anchor="middle" fill="#bad7f0" :font-size="canvasWidth < 500 ? 13 : 15">
          <tspan v-for="(part, lineIndex) in labelLines(node.label)" :key="lineIndex" :x="node.x"
            :dy="lineIndex ? 17 : 0">
            {{ part }}
          </tspan>
        </text>
      </g>
    </svg>
    <div class="graph-legend">
      <span> <i class="dot cyan" />课程知识点</span>
      <span> <i class="dot amber" />当前选中 </span>
      <span>知识关系</span>
    </div>
  </div>
</template>
<script lang="ts">
import { createComponentRuntime } from "../utils/componentRuntime";
import { defineComponent, type PropType } from "vue";
import type { GraphNode, GraphEdge } from "../types/domain";
import { motionAllowed } from "../utils/motion";
import { navigation } from "../utils/navigation";
import { createGraphAnimation } from "../utils/graphAnimation";
const runtime = createComponentRuntime<{
  hasDrawn: boolean;
  animation: ReturnType<typeof createGraphAnimation>;
  resize: () => void;
  resizeObserver: ResizeObserver;
  visibility: () => void;
  observer: IntersectionObserver;
  frame: number;
  replay: boolean;
}>();

export default defineComponent({
  name: "KnowledgeGraph",
  // 只负责绘制和选择；业务数据统一由父页面从当前账号接口传入。
  props: {
    title: { type: String, default: "知识点之间的关系" },
    selected: { type: String, default: undefined },
    nodes: { type: Array as PropType<GraphNode[]>, default: () => [] },
    edges: { type: Array as PropType<GraphEdge[]>, default: () => [] },
    playback: { type: Boolean, default: true },
  },
  data: () => ({
    localSelected: "",
    phase: "waiting",
    inViewport: false,
    pageHidden: document.hidden,
    canvasWidth: 760,
  }),
  computed: {
    activeSelected() {
      return this.selected === undefined ? this.localSelected : this.selected;
    },
    selectedNode() {
      return this.projectedNodes.find(
        (node) => node.id === this.activeSelected,
      );
    },
    projectedNodes() {
      // 逻辑坐标仍按760×300保存；仅投影到当前容器，不回写业务节点。
      const padding = Math.min(72, Math.max(36, this.canvasWidth * 0.16));
      return this.nodes.map((node) => ({
        ...node,
        x: padding + (node.x / 760) * (this.canvasWidth - padding * 2),
        y: 40 + (node.y / 300) * 210,
      }));
    },
    motionReduced() {
      return !motionAllowed();
    },
    canPlay() {
      return (
        this.playback &&
        this.inViewport &&
        !this.pageHidden &&
        !navigation.overlayVisible &&
        !navigation.overlayLeaving
      );
    },
    flowEdges() {
      return this.validEdges.slice(0, 24);
    },
    graphSignature() {
      return JSON.stringify([
        this.nodes.map((n) => [n.id, n.x, n.y]),
        this.validEdges,
      ]);
    },
    validEdges() {
      return this.edges.filter(
        (edge) =>
          Array.isArray(edge) &&
          edge.length === 2 &&
          edge.every(
            (index) =>
              Number.isInteger(index) &&
              this.nodes[index] &&
              Number.isFinite(Number(this.nodes[index].x)) &&
              Number.isFinite(Number(this.nodes[index].y)),
          ),
      );
    },
    glowId() {
      return "graph-glow-" + this._uid;
    },
  },
  watch: {
    canvasWidth() {
      this.queueAnimation(false);
    },
    graphSignature() {
      runtime(this).hasDrawn = false;
      this.queueAnimation(true);
    },
    motionReduced() {
      this.queueAnimation(false);
    },
    canPlay(value) {
      runtime(this).animation?.setPlaying(value);
    },
    activeSelected() {
      this.$nextTick(() => {
        if (!this._isDestroyed) runtime(this).animation?.select();
      });
    },
  },
  mounted() {
    runtime(this).resize = () => {
      const width = this.$el.clientWidth;
      if (width > 0 && Math.abs(width - this.canvasWidth) > 0.5)
        this.canvasWidth = width;
    };
    runtime(this).resize();
    if ("ResizeObserver" in window) {
      runtime(this).resizeObserver = new ResizeObserver(runtime(this).resize);
      runtime(this).resizeObserver.observe(this.$el);
    } else (window as Window).addEventListener("resize", runtime(this).resize);
    runtime(this).animation = createGraphAnimation(this.$el, (value) => {
      this.phase = value;
      if (value === "flowing" || value === "static") runtime(this).hasDrawn = true;
    });
    runtime(this).visibility = () => {
      this.pageHidden = document.hidden;
    };
    document.addEventListener("visibilitychange", runtime(this).visibility);
    if ("IntersectionObserver" in window) {
      runtime(this).observer = new IntersectionObserver(
        (entries) => {
          this.inViewport = entries[0].isIntersecting;
        },
        { threshold: 0.06 },
      );
      runtime(this).observer.observe(this.$el);
    } else this.inViewport = true;
    this.queueAnimation(true);
  },
  beforeDestroy() {
    cancelAnimationFrame(runtime(this).frame);
    runtime(this).observer?.disconnect();
    runtime(this).resizeObserver?.disconnect();
    window.removeEventListener("resize", runtime(this).resize);
    document.removeEventListener("visibilitychange", runtime(this).visibility);
    runtime(this).animation?.destroy();
  },
  methods: {
    labelLines(label) {
      const chars = Array.from(label || "");
      const limit = Math.max(
        4,
        Math.min(
          9,
          Math.floor(
            (this.canvasWidth - 30) / 3 / (this.canvasWidth < 500 ? 13 : 15),
          ),
        ),
      );
      if (chars.length <= limit) return [chars.join("")];
      return [
        chars.slice(0, limit).join(""),
        chars.slice(limit, limit * 2 - 1).join("") +
        (chars.length > limit * 2 - 1 ? "…" : ""),
      ];
    },
    choose(node) {
      if (this.selected === undefined) this.localSelected = node.id;
      this.$emit(
        "select",
        this.nodes.find((item) => item.id === node.id) || node,
      );
    },
    touchesSelection(edge) {
      return edge.some((index) => this.nodes[index].id === this.activeSelected);
    },
    queueAnimation(replay) {
      if (!runtime(this).animation) return;
      runtime(this).replay = runtime(this).replay || replay;
      cancelAnimationFrame(runtime(this).frame);
      runtime(this).frame = requestAnimationFrame(() =>
        this.$nextTick(() => {
          if (this._isDestroyed) return;
          runtime(this).animation.setPlaying(this.canPlay);
          runtime(this).animation.rebuild({
            reduced: this.motionReduced,
            draw: !!runtime(this).replay && !runtime(this).hasDrawn,
          });
          runtime(this).replay = false;
        }),
      );
    },
    line(edge) {
      const a = this.projectedNodes[edge[0]],
        b = this.projectedNodes[edge[1]];
      return `M${a.x},${a.y} L${b.x},${b.y}`;
    },
  },
});
</script>

<style scoped>
/* 本组件的布局、状态、动效与响应式样式。 */
.knowledge-graph {
  @apply tw-relative tw-w-full tw-min-w-0;
}
.knowledge-graph[data-phase="waiting"] .graph-link {
  opacity: 0;
}
.knowledge-graph .graph-link {
  stroke: #207fc0;
  stroke-linecap: round;
  transition: stroke 0.2s, stroke-width 0.2s;
  @apply tw-pointer-events-none;
}
.knowledge-graph .graph-link.is-active {
  stroke: #e2b46d;
  stroke-width: 2;
}
.knowledge-graph .graph-packet {
  opacity: 0;
}
.knowledge-graph .graph-packet .packet-halo {
  fill: #32bcff;
  opacity: 0.65;
}
.knowledge-graph .graph-packet .packet-core {
  fill: #d6faff;
}
.knowledge-graph .graph-packet.is-active .packet-halo {
  fill: #ffc777;
}
.knowledge-graph .graph-packet.is-active .packet-core {
  fill: #fff0cb;
}
.knowledge-graph .selection-wave {
  opacity: 0;
  stroke-width: 1.2;
}
.knowledge-graph .graph-node.is-selected text {
  fill: #ffe6a9;
  @apply tw-font-semibold;
}
.knowledge-graph .node-hit {
  stroke: none !important;
}
.knowledge-graph.motion-static .graph-packet,
.knowledge-graph.motion-static .selection-wave {
  opacity: 0 !important;
}
.knowledge-graph > svg {
  @apply tw-block tw-w-full;
  height: 300px;
  @apply tw-min-h-0;
  @apply tw-overflow-hidden;
}
.knowledge-graph .graph-node {
  @apply tw-cursor-pointer;
}
.knowledge-graph .graph-node:hover circle {
  stroke: white;
}
.knowledge-graph .graph-node:focus {
  outline: none;
}
.knowledge-graph .graph-node:focus circle:last-of-type {
  stroke: white;
  stroke-width: 3px;
}
.knowledge-graph .graph-legend {
  @apply tw-flex;
  @apply tw-gap-[20px];
  @apply tw-items-center;
  color: #8eb3d1;
  font-size: 10px;
  padding: 0 3px 9px;
}
.knowledge-graph .graph-legend > span {
  @apply tw-inline-flex;
  @apply tw-gap-[7px];
  @apply tw-items-center;
}
.knowledge-graph .graph-legend > span:last-child {
  margin-left: auto;
}
@media (max-width: 767px) {
  .knowledge-graph > svg {
    @apply tw-min-h-0;
  }
  .knowledge-graph .graph-legend {
    font-size: 9px;
    @apply tw-gap-[12px];
  }
  .knowledge-graph .graph-legend > span:last-child {
    @apply tw-hidden;
  }
}
</style>
