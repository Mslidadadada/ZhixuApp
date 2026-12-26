<template>
  <div ref="chart" class="practice-activity-chart" role="img" :aria-label="description" />
</template>

<script lang="ts">
import { createComponentRuntime } from "../utils/componentRuntime";
import { defineComponent, type PropType } from "vue";
import type { ActivityDay } from "../types/domain";
import { init, use } from "echarts/core";
import { BarChart } from "echarts/charts";
import { GridComponent, TooltipComponent } from "echarts/components";
import { SVGRenderer } from "echarts/renderers";
import { motionAllowed } from "../utils/motion";

use([BarChart, GridComponent, TooltipComponent, SVGRenderer]);

const runtime = createComponentRuntime<{
  chart: ReturnType<typeof init>;
  visibility: IntersectionObserver;
  size: ResizeObserver;
}>();

const refs = (component: { $refs: unknown }) => component.$refs as {
  chart: HTMLElement;
};

export default defineComponent({
  name: "PracticeActivityChart",
  props: { days: { type: Array as PropType<ActivityDay[]>, required: true } },
  computed: {
    animate() {
      return motionAllowed();
    },
    description() {
      const counts = this.days.map(({ label, count }) => `${label} ${count} 次`).join("，");
      return `最近七天每日作答次数。${counts}`;
    },
  },
  watch: {
    days: "renderChart",
    animate(enabled) {
      if (!enabled && !runtime(this).chart) this.mountChart();
      else this.renderChart();
    },
  },
  mounted() {
    if (!this.animate || !("IntersectionObserver" in window)) {
      this.mountChart();
      return;
    }
    runtime(this).visibility = new IntersectionObserver(([entry]) => {
      if (entry.isIntersecting) this.mountChart();
    }, { threshold: 0.15 });
    runtime(this).visibility.observe(refs(this).chart);
  },
  beforeDestroy() {
    runtime(this).visibility?.disconnect();
    runtime(this).size?.disconnect();
    window.removeEventListener("resize", this.resizeChart);
    runtime(this).chart?.dispose();
  },
  methods: {
    mountChart() {
      if (runtime(this).chart) return;
      runtime(this).visibility?.disconnect();
      runtime(this).chart = init(refs(this).chart, null, { renderer: "svg" });
      this.renderChart();
      if ("ResizeObserver" in window) {
        runtime(this).size = new ResizeObserver(this.resizeChart);
        runtime(this).size.observe(refs(this).chart);
      } else {
        (window as Window).addEventListener("resize", this.resizeChart);
      }
    },
    resizeChart() {
      if (!runtime(this).chart) return;
      const element = refs(this).chart;
      if (element.clientWidth !== runtime(this).chart.getWidth() || element.clientHeight !== runtime(this).chart.getHeight()) {
        runtime(this).chart.resize();
      }
    },
    renderChart() {
      if (!runtime(this).chart) return;
      runtime(this).chart.setOption({
        animation: this.animate,
        animationDuration: 760,
        animationDurationUpdate: 460,
        animationEasing: "cubicOut",
        animationEasingUpdate: "cubicInOut",
        grid: { left: 42, right: 14, top: 27, bottom: 34 },
        tooltip: {
          trigger: "axis",
          axisPointer: { type: "shadow", shadowStyle: { color: "#25baf31a" } },
          confine: true,
          renderMode: "richText",
          backgroundColor: "#0d263b",
          borderColor: "#315b74",
          textStyle: { color: "#e3f4ff", fontSize: 12 },
          valueFormatter: (value) => `${value} 次`,
        },
        xAxis: {
          type: "category",
          data: this.days.map(({ label }) => label),
          axisTick: { show: false },
          axisLine: { lineStyle: { color: "#29475c" } },
          axisLabel: { color: "#93b6d2", fontSize: 10, interval: 0, margin: 12 },
        },
        yAxis: {
          type: "value",
          minInterval: 1,
          splitNumber: 4,
          axisLabel: { color: "#93b6d2", fontSize: 10 },
          splitLine: { lineStyle: { color: "#24445a", type: "dashed" } },
        },
        series: [{
          id: "daily-attempts",
          type: "bar",
          name: "作答次数",
          data: this.days.map(({ key, label, count }) => ({ id: key, name: label, value: count })),
          barMaxWidth: 38,
          itemStyle: {
            borderRadius: [5, 5, 0, 0],
            color: {
              type: "linear", x: 0, y: 0, x2: 0, y2: 1,
              colorStops: [{ offset: 0, color: "#50d9ff" }, { offset: 1, color: "#137fbf" }],
            },
          },
          emphasis: { itemStyle: { color: "#8de9ff" } },
          label: {
            show: true,
            position: "top",
            color: "#d9efff",
            fontSize: 11,
            formatter: ({ value }) => value > 0 ? String(value) : "",
          },
          animationDelay: (index) => index * 55,
        }],
      });
    },
  },
});
</script>

<style scoped>
.practice-activity-chart {
  @apply tw-w-full tw-min-w-0 tw-h-full;
}
</style>
