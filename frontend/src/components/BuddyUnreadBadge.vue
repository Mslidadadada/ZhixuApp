<template>
  <span v-if="count > 0" class="buddy-unread-badge">
    <span class="tw-sr-only">{{ count }} 条未读消息</span>
    <span aria-hidden="true">{{ count > 99 ? "99+" : count }}</span>
  </span>
</template>

<script lang="ts">
import { defineComponent } from "vue";

export default defineComponent({
  name: "BuddyUnreadBadge",
  props: { count: { type: Number, default: 0 } },
});
</script>

<style scoped>
.buddy-unread-badge {
  @apply tw-inline-flex tw-flex-none tw-items-center tw-justify-center tw-whitespace-nowrap tw-rounded-full tw-font-bold;
  min-width: 17px;
  height: 17px;
  padding: 0 4px;
  font-size: 10px;
  background: #ff7d86;
  color: #24121c;
  font-variant-numeric: tabular-nums;
}
</style>
