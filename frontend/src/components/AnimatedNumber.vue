<template>
  <span class="animated-number">
    <span aria-hidden="true">{{ Math.round(tweenValue) }}</span>
    <span class="sr-only">{{ value }}</span>
  </span>
</template>
<script lang="ts">
import { defineComponent } from "vue";
import animatedValue from '../mixins/animatedValue'
export default defineComponent({ name: 'AnimatedNumber', mixins: [animatedValue] })
</script>

<style scoped>
/* 本组件的布局、状态、动效与响应式样式。 */
.animated-number {
  font-variant-numeric: tabular-nums;
}
</style>
