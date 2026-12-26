<template>
  <section aria-labelledby="page-title">
    <header class="page-heading">
      <div>
        <h1 id="page-title">操作日志</h1>
        <p class="page-description">查看管理员归档和恢复课程的记录。</p>
      </div>
      <el-button icon="el-icon-refresh" :disabled="loading" @click="changePage()">刷新日志</el-button>
    </header>
    <div class="list-panel">
      <list-state :loading="loading" :error="error" :empty="rows.length === 0" empty-message="暂无课程归档或恢复记录。" @retry="changePage()" />
      <div v-if="!loading && !error && rows.length" class="table-scroll" role="region" aria-label="操作日志列表" tabindex="0">
        <table class="data-table">
          <thead><tr><th scope="col">操作时间</th><th scope="col">管理员</th><th scope="col">操作</th><th scope="col">课程名称</th><th scope="col">所属用户 ID</th></tr></thead>
          <tbody>
            <tr v-for="entry in rows" :key="entry.id">
              <td class="time-cell"><time :datetime="entry.createdAt">{{ formatDate(entry.createdAt) }}</time></td>
              <td>{{ entry.adminName }}</td>
              <td>
                <span class="tag" :class="{ 'tag-green': entry.action === 'course.restore' }">
                  {{ entry.action === 'course.archive' ? '归档课程' : '恢复课程' }}
                </span>
              </td>
              <th scope="row">
                {{ entry.courseName }}
                <span class="cell-detail">{{ entry.courseId }}</span>
              </th>
              <td class="id-cell">{{ entry.ownerId }}</td>
            </tr>
          </tbody>
        </table>
      </div>
      <list-pagination v-if="!error" :page="page" :page-size="pageSize" :total="total" :busy="loading" @change="changePage" />
    </div>
  </section>
</template>

<script lang="ts">
import { defineComponent } from 'vue'
import { adminApi } from '../api'
import ListPagination from './ListPagination.vue'
import ListState from './ListState.vue'
import { formatDate, usePagedList } from './listing'

export default defineComponent({
  name: 'AuditPage',
  components: { ListPagination, ListState },
  setup() {
    const list = usePagedList((limit, offset) => adminApi.audit({ limit, offset }))
    return { ...list, formatDate }
  },
})
</script>
