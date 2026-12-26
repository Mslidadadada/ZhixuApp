<template>
  <div class="admin-layout">
    <a class="skip-link" href="#admin-content" @click.prevent="focusContent">跳至主要内容</a>
    <sidebar />
    <div class="admin-workspace">
      <header class="admin-header">
        <div class="location" aria-label="当前位置">
          <span>管理后台</span>
          <i class="el-icon-arrow-right" aria-hidden="true" />
          <strong>{{ title }}</strong>
        </div>
        <div class="account">
          <span class="account-avatar" aria-hidden="true">{{ avatar }}</span>
          <span class="account-name">{{ displayName }}</span>
          <el-button class="logout" size="small" :loading="signingOut" @click="logout">退出登录</el-button>
        </div>
      </header>
      <div v-if="logoutError" class="layout-error" role="alert">{{ logoutError }}</div>
      <app-main />
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent } from 'vue'
import AppMain from './components/AppMain.vue'
import Sidebar from './components/Sidebar.vue'
import { ApiError, errorMessage } from '../api'
import { session, signOut } from '../session'

export default defineComponent({
  name: 'AdminLayout',
  components: { AppMain, Sidebar },
  data: () => ({ signingOut: false, logoutError: '' }),
  computed: {
    title(): string {
      return this.$route.meta?.title || '总览'
    },
    displayName(): string {
      return session.admin?.displayName || session.admin?.username || '管理员'
    },
    avatar(): string {
      return Array.from(this.displayName)[0] || '管'
    },
  },
  methods: {
    focusContent() {
      document.getElementById('admin-content')?.focus()
    },
    async logout() {
      if (this.signingOut) return
      this.signingOut = true
      this.logoutError = ''
      try {
        await signOut()
        await this.$router.replace({ name: 'login' })
      } catch (error) {
        if (error instanceof ApiError && error.status === 401) return
        this.logoutError = `退出失败。${errorMessage(error)}`
      } finally {
        this.signingOut = false
      }
    },
  },
})
</script>
