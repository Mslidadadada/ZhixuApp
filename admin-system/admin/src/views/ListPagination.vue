<template>
  <nav class="list-pagination" aria-label="列表分页">
    <span>共 {{ total }} 条</span>
    <div class="pagination-controls">
      <el-button size="small" :disabled="page <= 1 || busy" @click="$emit('change', page - 1)">上一页</el-button>
      <span aria-live="polite">{{ page }} / {{ pages }}</span>
      <el-button size="small" :disabled="page >= pages || busy" @click="$emit('change', page + 1)">下一页</el-button>
    </div>
  </nav>
</template>

<script lang="ts">
import { defineComponent } from 'vue'

export default defineComponent({
  name: 'ListPagination',
  props: {
    page: { type: Number, required: true },
    pageSize: { type: Number, required: true },
    total: { type: Number, required: true },
    busy: Boolean,
  },
  computed: {
    pages(): number {
      return Math.max(1, Math.ceil(this.total / this.pageSize))
    },
  },
})
</script>
