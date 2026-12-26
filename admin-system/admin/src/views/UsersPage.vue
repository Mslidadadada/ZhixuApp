<template>
  <section aria-labelledby="page-title">
    <header class="page-heading">
      <div>
        <h1 id="page-title">用户管理</h1>
        <p class="page-description">按账号类型、姓名或邮箱查找用户。</p>
      </div>
    </header>
    <div class="list-panel">
      <form class="filters" role="search" aria-label="筛选用户" @submit.prevent="search">
        <div class="field search-field">
          <label for="users-search">关键词</label>
          <el-input id="users-search" v-model="keyword" prefix-icon="el-icon-search" placeholder="姓名或邮箱" clearable />
        </div>
        <div class="field">
          <label for="users-kind">账号类型</label>
          <select id="users-kind" v-model="kind" @change="search">
            <option value="all">全部账号</option>
            <option value="registered">注册用户</option>
            <option value="guest">体验用户</option>
          </select>
        </div>
        <div class="filter-actions">
          <el-button type="primary" native-type="submit">搜索</el-button>
          <el-button @click="reset">重置</el-button>
        </div>
      </form>
      <list-state :loading="loading" :error="error" :empty="rows.length === 0" empty-message="没有符合条件的用户。" @retry="changePage()" />
      <div v-if="!loading && !error && rows.length" class="table-scroll" role="region" aria-label="用户列表" tabindex="0">
        <table class="data-table">
          <thead><tr><th scope="col">用户姓名</th><th scope="col">邮箱</th><th scope="col">账号类型</th><th scope="col">邮箱验证</th><th scope="col">创建时间</th></tr></thead>
          <tbody>
            <tr v-for="user in rows" :key="user.id">
              <th scope="row">{{ user.name || '未命名用户' }}</th>
              <td>{{ user.email || '—' }}</td>
              <td><span class="tag" :class="{ 'tag-brand': !user.isGuest }">{{ user.isGuest ? '体验用户' : '注册用户' }}</span></td>
              <td>{{ user.email ? (user.emailVerified ? '已验证' : '未验证') : '—' }}</td>
              <td class="time-cell"><time :datetime="user.createdAt">{{ formatDate(user.createdAt) }}</time></td>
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
import { adminApi, type UserKind } from '../api'
import ListPagination from './ListPagination.vue'
import ListState from './ListState.vue'
import { formatDate, usePagedList } from './listing'

export default defineComponent({
  name: 'UsersPage',
  components: { ListPagination, ListState },
  setup() {
    const keyword = ref('')
    const kind = ref<UserKind>('all')
    let filters = { q: '', kind: kind.value }
    const list = usePagedList((limit, offset) => adminApi.users({ ...filters, limit, offset }))

    function search() {
      filters = { q: keyword.value.trim(), kind: kind.value }
      void list.changePage(1)
    }

    function reset() {
      keyword.value = ''
      kind.value = 'all'
      search()
    }

    return { ...list, keyword, kind, formatDate, search, reset }
  },
})
</script>
