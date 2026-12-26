<template>
  <div ref="host" class="chart-host" role="img" :aria-label="label" />
</template>

<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { init, use, type ComposeOption } from 'echarts/core'
import { BarChart, PieChart, type BarSeriesOption, type PieSeriesOption } from 'echarts/charts'
import { GridComponent, TooltipComponent, type GridComponentOption, type TooltipComponentOption } from 'echarts/components'
import { SVGRenderer } from 'echarts/renderers'

type DashboardOption = ComposeOption<BarSeriesOption | PieSeriesOption | GridComponentOption | TooltipComponentOption>

use([BarChart, PieChart, GridComponent, TooltipComponent, SVGRenderer])

const props = defineProps<{ option: DashboardOption; label: string }>()
const host = ref<HTMLElement | null>(null)
let chart: ReturnType<typeof init> | undefined
let observer: ResizeObserver | undefined

function resize() {
  chart?.resize()
}

watch(() => props.option, (option) => chart?.setOption(option, { notMerge: true }))

onMounted(() => {
  const element = host.value
  if (!element) return
  chart = init(element, null, { renderer: 'svg' })
  chart.setOption(props.option)
  if (typeof ResizeObserver !== 'undefined') {
    observer = new ResizeObserver(resize)
    observer.observe(element)
  } else {
    window.addEventListener('resize', resize)
  }
})

onBeforeUnmount(() => {
  observer?.disconnect()
  window.removeEventListener('resize', resize)
  chart?.dispose()
})
</script>

<style scoped>
.chart-host {
  @apply tw-h-full tw-w-full;
}
</style>
