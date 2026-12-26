<template>
  <section aria-labelledby="page-title">
    <header class="page-heading">
      <div>
        <h1 id="page-title">课程管理</h1>
        <p class="page-description">查找平台课程，并按需归档或恢复。</p>
      </div>
    </header>
    <div class="list-panel">
      <form class="filters" role="search" aria-label="筛选课程" @submit.prevent="search">
        <div class="field search-field">
          <label for="courses-search">关键词</label>
          <el-input id="courses-search" v-model="keyword" prefix-icon="el-icon-search" placeholder="课程名称或教师" clearable />
        </div>
        <div class="field">
          <label for="courses-status">课程状态</label>
          <select id="courses-status" v-model="status" @change="search">
            <option value="all">全部状态</option>
            <option value="active">未归档</option>
            <option value="archived">已归档</option>
          </select>
        </div>
        <div class="filter-actions">
          <el-button type="primary" native-type="submit">搜索</el-button>
          <el-button @click="reset">重置</el-button>
        </div>
      </form>
      <p v-if="actionError" class="list-feedback feedback feedback-error" role="alert">{{ actionError }}</p>
      <p v-if="success" class="list-feedback feedback feedback-success" role="status">{{ success }}</p>
      <list-state :loading="loading" :error="error" :empty="rows.length === 0" empty-message="没有符合条件的课程。" @retry="changePage()" />
      <div v-if="!loading && !error && rows.length" class="table-scroll" role="region" aria-label="课程列表" tabindex="0">
        <table class="data-table">
          <thead><tr><th scope="col">课程名称</th><th scope="col">教师</th><th scope="col">所属用户</th><th scope="col">状态</th><th scope="col">创建时间</th><th scope="col">操作</th></tr></thead>
          <tbody>
            <tr v-for="course in rows" :key="courseKey(course)">
              <th scope="row">{{ course.name || '未命名课程' }}</th>
              <td>{{ course.teacher || '—' }}</td>
              <td>
                {{ course.ownerName || '未命名用户' }}
                <span class="cell-detail">{{ course.ownerId }}</span>
              </td>
              <td><span class="tag" :class="{ 'tag-green': !course.archived }">{{ course.archived ? '已归档' : '未归档' }}</span></td>
              <td class="time-cell"><time :datetime="course.createdAt">{{ formatDate(course.createdAt) }}</time></td>
              <td>
                <el-button
                  size="small"
                  :disabled="pendingKey !== null"
                  :aria-label="`${course.archived ? '恢复' : '归档'}课程 ${course.name}`"
                  @click="changeArchive(course)"
                >{{ course.archived ? '恢复' : '归档' }}</el-button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <list-pagination v-if="!error" :page="page" :page-size="pageSize" :total="total" :busy="loading" @change="changePage" />
    </div>
  </section>
</template>

<script lang="ts">
import { defineComponent, ref } from 'vue'
import MessageBox from 'element-ui/lib/message-box'
import { adminApi, errorMessage, type CourseRow, type CourseStatus } from '../api'
import ListPagination from './ListPagination.vue'
import ListState from './ListState.vue'
import { formatDate, usePagedList } from './listing'

function courseKey(course: CourseRow): string {
  return JSON.stringify([course.ownerId, course.id])
}

export default defineComponent({
  name: 'CoursesPage',
  components: { ListPagination, ListState },
  setup() {
    const keyword = ref('')
    const status = ref<CourseStatus>('all')
    let filters = { q: '', status: status.value }
    const list = usePagedList((limit, offset) => adminApi.courses({ ...filters, limit, offset }))
    const pendingKey = ref<string | null>(null)
    const actionError = ref('')
    const success = ref('')

    function search() {
      filters = { q: keyword.value.trim(), status: status.value }
      void list.changePage(1)
    }

    function reset() {
      keyword.value = ''
      status.value = 'all'
      search()
    }

    async function changeArchive(course: CourseRow) {
      if (pendingKey.value !== null) return
      pendingKey.value = courseKey(course)
      actionError.value = ''
      success.value = ''
      const archived = !course.archived
      const verb = archived ? '归档' : '恢复'

      try {
        await MessageBox.confirm(
          `确定${verb}「${course.name}」吗？所属用户为${course.ownerName || course.ownerId}。`,
          `${verb}课程`,
          { confirmButtonText: `确认${verb}`, cancelButtonText: '取消', closeOnClickModal: false, type: 'warning' },
        )
      } catch {
        pendingKey.value = null
        return
      }

      try {
        await adminApi.setCourseArchived(course, archived)
        success.value = `已${verb}课程「${course.name}」。`
        await list.changePage()
      } catch (error) {
        actionError.value = `${verb}失败。${errorMessage(error)}`
      } finally {
        pendingKey.value = null
      }
    }

    return { ...list, keyword, status, formatDate, courseKey, search, reset, pendingKey, actionError, success, changeArchive }
  },
})
</script>
