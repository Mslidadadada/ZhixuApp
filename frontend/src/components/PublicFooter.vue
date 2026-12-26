<template>
  <footer class="public-footer">
    <slot />
  </footer>
</template>
<script lang="ts">
import { defineComponent } from "vue";
export default defineComponent({ name: 'PublicFooter' })
</script>

<style scoped>
/* 本组件的布局、状态、动效与响应式样式。 */
.public-footer {
  @apply tw-flex tw-justify-between tw-items-center;
  @apply tw-gap-[24px];
  padding: 24px 4.5%;
  color: #83a8c8;
  font-size: 12px;
}
@media (max-width: 767px) {
  .public-footer {
    padding: 20px;
    @apply tw-flex-wrap;
    font-size: 10px;
    @apply tw-gap-[15px];
  }
  .public-footer .brand {
    @apply tw-hidden;
  }
}
</style>
