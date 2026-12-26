<template>
  <header class="public-header">
    <slot />
  </header>
</template>
<script lang="ts">
import { defineComponent } from "vue";
export default defineComponent({ name: 'PublicHeader' })
</script>

<style scoped>
/* 本组件的布局、状态、动效与响应式样式。 */
.public-header {
  @apply tw-flex tw-items-center tw-justify-between;
  padding: 28px 4.5%;
  @apply tw-gap-[20px];
  min-height: 96px;
  @apply tw-relative;
  z-index: 2;
}
@media (max-width: 767px) {
  .public-header {
    padding: 20px;
    min-height: 80px;
    @apply tw-gap-[15px];
  }
  .public-header ::v-deep .brand {
    @apply tw-gap-[8px];
  }
  .public-header ::v-deep .brand svg {
    width: 37px;
    height: 34px;
  }
  .public-header ::v-deep .brand strong {
    font-size: 19px;
  }
  .public-header ::v-deep .brand small {
    font-size: 9px;
  }
  .public-header .text-button {
    font-size: 11px;
  }
  .public-header .button {
    font-size: 11px;
    @apply tw-gap-[5px];
    padding: 8px 12px;
    min-height: 38px;
  }
}
</style>
