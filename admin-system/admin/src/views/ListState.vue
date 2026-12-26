<template>
  <div v-if="loading" class="list-state" role="status">
    <i class="el-icon-loading" aria-hidden="true" />
    <span>正在加载…</span>
  </div>
  <div v-else-if="error" class="list-state" role="alert">
    <i class="el-icon-warning-outline" aria-hidden="true" />
    <span>{{ error }}</span>
    <el-button size="small" @click="$emit('retry')">重试</el-button>
  </div>
  <div v-else-if="empty" class="list-state" role="status">
    <i class="el-icon-document" aria-hidden="true" />
    <span>{{ emptyMessage }}</span>
  </div>
</template>

<script lang="ts">
import { defineComponent } from 'vue'

export default defineComponent({
  name: 'ListState',
  props: {
    loading: Boolean,
    error: { type: String, default: '' },
    empty: Boolean,
    emptyMessage: { type: String, default: '暂无记录。' },
  },
})
</script>
