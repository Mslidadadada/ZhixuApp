<template>
  <div class="overview-grid chart-grid" aria-label="平台统计图">
    <section v-for="card in charts" :key="card.id" class="overview-card chart-card"
      :class="{ 'overview-resources': card.id === 'resources' }" :aria-labelledby="'chart-title-' + card.id">
      <header class="chart-heading">
        <h2 :id="'chart-title-' + card.id">{{ card.title }}</h2>
        <span class="chart-unit">{{ card.unit }}</span>
      </header>
      <div v-if="card.hasData" class="chart-stage">
        <DashboardChart :option="card.option" :label="card.description" />
        <div v-if="card.id === 'users'" class="chart-center" aria-hidden="true">
          <strong>{{ number(summary.users) }}</strong>
          <span>用户</span>
        </div>
      </div>
      <p v-else class="chart-stage chart-empty">{{ card.empty }}</p>
      <ul v-if="card.id === 'users' && card.hasData" class="chart-legend" aria-label="用户构成比例">
        <li v-for="slice in userGroups" :key="slice.name">
          <i :style="{ backgroundColor: slice.color }" aria-hidden="true" />
          <span>{{ slice.name }}</span>
          <strong>{{ percent(summary.users ? slice.value / summary.users : 0) }}</strong>
        </li>
      </ul>
    </section>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import type { Overview } from '../api'
import DashboardChart from './DashboardChart.vue'

const props = defineProps<{ summary: Overview }>()
const number = new Intl.NumberFormat('zh-CN').format
const percent = new Intl.NumberFormat('zh-CN', { style: 'percent', maximumFractionDigits: 1 }).format
const teal = '#14697a'
const blue = '#6996b7'
const muted = '#506578'
const line = '#d9e2ea'
const textStyle = { color: muted, fontFamily: 'Microsoft YaHei UI, PingFang SC, Noto Sans SC, sans-serif' }
const tooltip = {
  confine: true,
  renderMode: 'richText' as const,
  backgroundColor: '#ffffff',
  borderColor: line,
  textStyle,
}
const baseOption = { animation: false, textStyle }
const categoryAxis = {
  type: 'category' as const,
  axisLine: { show: false },
  axisTick: { show: false },
  axisLabel: { color: muted, interval: 0 },
}
const valueAxis = {
  type: 'value' as const,
  min: 0,
  minInterval: 1,
  splitNumber: 4,
  axisLabel: { color: muted, hideOverlap: true },
  splitLine: { lineStyle: { color: line } },
}

const userGroups = computed(() => [
  { name: '注册用户', value: props.summary.registeredUsers, color: teal },
  { name: '体验用户', value: props.summary.guestUsers, color: blue },
])

const charts = computed(() => {
  const { users, courses, activeCourses, archivedCourses, materials, questions } = props.summary
  return [
    {
      id: 'users', title: '用户构成', unit: '人', hasData: users > 0, empty: '暂无用户记录',
      description: `用户构成。注册用户 ${number(props.summary.registeredUsers)} 人，体验用户 ${number(props.summary.guestUsers)} 人。`,
      option: {
        ...baseOption,
        tooltip: { ...tooltip, trigger: 'item' as const, valueFormatter: (value: unknown) => `${number(Number(value))} 人` },
        series: [{
          type: 'pie' as const,
          radius: ['57%', '81%'],
          label: { show: false },
          avoidLabelOverlap: false,
          emphasis: { scaleSize: 4 },
          data: userGroups.value.map(({ name, value, color }) => ({ name, value, itemStyle: { color } })),
        }],
      },
    },
    {
      id: 'courses', title: '课程状态', unit: '门', hasData: courses > 0, empty: '暂无课程记录',
      description: `课程状态。进行中 ${number(activeCourses)} 门，已归档 ${number(archivedCourses)} 门。`,
      option: {
        ...baseOption,
        grid: { left: 42, right: 20, top: 28, bottom: 34 },
        tooltip: { ...tooltip, trigger: 'axis' as const, valueFormatter: (value: unknown) => `${number(Number(value))} 门` },
        xAxis: { ...categoryAxis, data: ['进行中', '已归档'] },
        yAxis: valueAxis,
        series: [{
          type: 'bar' as const, name: '课程',
          barMaxWidth: 52,
          label: { show: true, position: 'top' as const, color: '#172c41', fontWeight: 600 },
          data: [
            { value: activeCourses, itemStyle: { color: teal, borderRadius: [4, 4, 0, 0] } },
            { value: archivedCourses, itemStyle: { color: blue, borderRadius: [4, 4, 0, 0] } },
          ],
        }],
      },
    },
    {
      id: 'resources', title: '资源数量', unit: '项', hasData: materials + questions > 0, empty: '暂无学习资料和题目',
      description: `资源数量。学习资料 ${number(materials)} 项，题库题目 ${number(questions)} 项。`,
      option: {
        ...baseOption,
        grid: { left: 68, right: 42, top: 23, bottom: 34 },
        tooltip: { ...tooltip, trigger: 'axis' as const, valueFormatter: (value: unknown) => `${number(Number(value))} 项` },
        xAxis: valueAxis,
        yAxis: { ...categoryAxis, data: ['学习资料', '题库题目'], inverse: true },
        series: [{
          type: 'bar' as const, name: '资源',
          barMaxWidth: 27,
          label: { show: true, position: 'right' as const, color: '#172c41', fontWeight: 600 },
          data: [
            { value: materials, itemStyle: { color: blue, borderRadius: [0, 4, 4, 0] } },
            { value: questions, itemStyle: { color: teal, borderRadius: [0, 4, 4, 0] } },
          ],
        }],
      },
    },
  ]
})
</script>

<style scoped>
.chart-grid { @apply tw-mt-4; }
.chart-card { @apply tw-flex tw-flex-col; }
.chart-heading {
  @apply tw-flex tw-items-baseline tw-justify-between tw-gap-3 tw-pb-3;
  border-bottom: 1px solid theme('colors.line');
}
.chart-heading h2 { @apply tw-m-0 tw-text-base tw-font-semibold tw-text-ink; }
.chart-unit { @apply tw-text-xs tw-text-muted; }
.chart-stage { @apply tw-relative tw-mt-2 tw-w-full; height: clamp(210px, 21vw, 280px); }
.chart-center {
  @apply tw-pointer-events-none tw-absolute tw-left-1/2 tw-top-1/2 tw-grid -tw-translate-x-1/2 -tw-translate-y-1/2 tw-text-center tw-text-sm tw-text-muted;
}
.chart-center strong { @apply tw-text-ink; font-size: clamp(18px, 2.4vw, 28px); line-height: 1.15; font-variant-numeric: tabular-nums; }
.chart-legend { @apply tw-m-0 tw-flex tw-list-none tw-flex-wrap tw-justify-center tw-gap-x-5 tw-gap-y-2 tw-p-0 tw-text-xs tw-text-muted; }
.chart-legend li { @apply tw-flex tw-items-center tw-gap-1.5; }
.chart-legend i { @apply tw-h-2 tw-w-2 tw-rounded-sm; }
.chart-legend strong { @apply tw-text-ink; font-variant-numeric: tabular-nums; }
.chart-empty { @apply tw-grid tw-place-items-center tw-text-sm tw-text-muted; }
</style>
