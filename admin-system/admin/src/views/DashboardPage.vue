<template>
  <section aria-labelledby="page-title">
    <header class="page-heading">
      <div>
        <h1 id="page-title">平台总览</h1>
        <p class="page-description">查看用户、课程与学习资源的当前数量。</p>
      </div>
      <el-button icon="el-icon-refresh" aria-label="刷新数据" :disabled="loading" @click="load">刷新数据</el-button>
    </header>
    <div v-if="(loading && !summary) || error" class="list-panel">
      <list-state :loading="loading" :error="error" @retry="load" />
    </div>
    <div v-if="summary" :aria-busy="loading ? 'true' : 'false'">
      <div class="overview-grid">
        <article class="overview-card">
          <div class="overview-label"><i class="el-icon-user" aria-hidden="true" />用户总数</div>
          <strong class="overview-value">{{ number(summary.users) }}</strong>
          <div class="overview-detail">
            <span>注册用户 <b>{{ number(summary.registeredUsers) }}</b></span>
            <span>体验用户 <b>{{ number(summary.guestUsers) }}</b></span>
          </div>
          <router-link class="overview-link" to="/users">查看用户 <i class="el-icon-arrow-right" aria-hidden="true" /></router-link>
        </article>
        <article class="overview-card">
          <div class="overview-label"><i class="el-icon-notebook-1" aria-hidden="true" />课程总数</div>
          <strong class="overview-value">{{ number(summary.courses) }}</strong>
          <div class="overview-detail">
            <span>进行中 <b>{{ number(summary.activeCourses) }}</b></span>
            <span>已归档 <b>{{ number(summary.archivedCourses) }}</b></span>
          </div>
          <router-link class="overview-link" to="/courses">查看课程 <i class="el-icon-arrow-right" aria-hidden="true" /></router-link>
        </article>
        <article class="overview-card overview-resources">
          <div class="overview-label"><i class="el-icon-folder-opened" aria-hidden="true" />学习资源</div>
          <dl class="resource-values">
            <div><dt>学习资料</dt><dd>{{ number(summary.materials) }}</dd></div>
            <div><dt>题库题目</dt><dd>{{ number(summary.questions) }}</dd></div>
          </dl>
        </article>
      </div>
      <dashboard-charts :summary="summary" />
    </div>
  </section>
</template>

<script lang="ts">
import { defineComponent } from 'vue'
import { adminApi, errorMessage, type Overview } from '../api'
import ListState from './ListState.vue'

const number = new Intl.NumberFormat('zh-CN')

export default defineComponent({
  name: 'DashboardPage',
  components: { ListState, DashboardCharts: () => import('./DashboardCharts.vue') },
  data: () => ({ summary: null as Overview | null, loading: true, error: '' }),
  mounted() {
    void this.load()
  },
  methods: {
    number: (value: number) => number.format(value),
    async load() {
      this.loading = true
      this.error = ''
      try {
        this.summary = await adminApi.overview()
      } catch (error) {
        this.error = errorMessage(error)
      } finally {
        this.loading = false
      }
    },
  },
})
</script>
