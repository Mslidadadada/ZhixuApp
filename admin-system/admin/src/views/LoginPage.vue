<template>
  <main class="login-page">
    <div class="login-inner">
      <div class="login-brand brand">
        <span class="brand-mark" aria-hidden="true"><i class="el-icon-reading" /></span>
        <span><strong>知序</strong><small>管理后台</small></span>
      </div>
      <section class="login-panel" aria-labelledby="login-title">
        <h1 id="login-title">管理员登录</h1>
        <p class="page-description">使用管理员账号进入知序管理后台。</p>
        <p v-if="noticeText" class="feedback" role="status">{{ noticeText }}</p>
        <form class="login-form" @submit.prevent="login">
          <div class="field">
            <label for="admin-username">管理员账号</label>
            <el-input
              id="admin-username"
              v-model="username"
              name="username"
              autocomplete="username"
              placeholder="请输入管理员账号"
              required
            />
          </div>
          <div class="field">
            <label for="admin-password">密码</label>
            <el-input
              id="admin-password"
              v-model="password"
              type="password"
              name="password"
              autocomplete="current-password"
              placeholder="请输入密码"
              required
            />
          </div>
          <p v-if="error" class="feedback feedback-error" role="alert">{{ error }}</p>
          <el-button type="primary" native-type="submit" class="tw-w-full" :loading="pending">登录</el-button>
        </form>
      </section>
    </div>
  </main>
</template>

<script lang="ts">
import { defineComponent } from 'vue'
import { ApiError, errorMessage } from '../api'
import { loginDestination } from '../router'
import { signIn, signInNotice } from '../session'

export default defineComponent({
  name: 'LoginPage',
  data: () => ({ username: '', password: '', pending: false, error: '' }),
  computed: {
    noticeText(): string {
      return signInNotice.message
    },
  },
  methods: {
    async login() {
      if (this.pending) return
      this.error = ''
      if (!this.username.trim() || !this.password) {
        this.error = '请输入管理员账号和密码。'
        return
      }
      this.pending = true
      try {
        await signIn(this.username, this.password)
        this.password = ''
        await this.$router.replace(loginDestination(this.$route.query.redirect))
      } catch (error) {
        this.error = error instanceof ApiError && error.status === 401 ? '管理员账号或密码不正确。' : errorMessage(error)
      } finally {
        this.pending = false
      }
    },
  },
})
</script>
