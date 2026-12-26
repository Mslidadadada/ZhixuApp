<template>
  <div class="rate-ring animated-ring" role="img" :aria-label="'正确率 ' + value + '%'" :data-value="value">
    <svg viewBox="0 0 88 88" aria-hidden="true">
      <circle class="ring-track" cx="44" cy="44" r="37" />
      <circle class="ring-progress" cx="44" cy="44" r="37" pathLength="100"
        :stroke-dasharray="Math.max(0, Math.min(100, tweenValue)) + ' 100'" />
    </svg>
    <strong aria-hidden="true">{{ Math.round(tweenValue) }}<small>%</small></strong>
  </div>
</template>
<script lang="ts">
import { defineComponent } from "vue";
import animatedValue from '../mixins/animatedValue'
export default defineComponent({ name: 'AnimatedRing', mixins: [animatedValue] })
</script>

<style scoped>
/* 本组件的布局、状态、动效与响应式样式。 */
.rate-ring {
  width: 88px;
  height: 88px;
  @apply tw-flex tw-items-center tw-justify-center;
  border-radius: 50%;
  background: conic-gradient(theme('colors.accent-cyan') var(--rate), #16354c 0);
  @apply tw-relative;
}
.rate-ring::before {
  content: '';
  @apply tw-absolute;
  inset: 7px;
  border-radius: 50%;
  background: #0c253a;
}
.rate-ring strong {
  @apply tw-relative;
  font-size: 24px;
}
.rate-ring small {
  font-size: 12px;
}
@media (max-width: 767px) {
  .rate-ring {
    width: 68px;
    height: 68px;
  }
}
.rate-ring.animated-ring {
  background: none;
}
.rate-ring.animated-ring::before {
  @apply tw-hidden;
}
.rate-ring.animated-ring svg {
  @apply tw-absolute;
  inset: 0;
  @apply tw-w-full tw-h-full;
  transform: rotate(-90deg);
  @apply tw-overflow-visible;
}
.rate-ring.animated-ring circle {
  fill: none;
  stroke-width: 7px;
}
.rate-ring.animated-ring .ring-track {
  stroke: #173c52;
}
.rate-ring.animated-ring .ring-progress {
  stroke: theme('colors.accent-cyan');
  stroke-linecap: round;
}
.rate-ring small {
  color: #98b6ce;
}
</style>
