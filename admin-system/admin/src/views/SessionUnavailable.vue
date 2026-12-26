<template>
  <main class="login-page">
    <section class="login-panel" aria-labelledby="session-title">
      <h1 id="session-title">暂时无法验证管理员会话</h1>
      <p class="page-description">恢复连接后，重试并返回刚才访问的页面。</p>
      <el-button type="primary" :loading="pending" @click="retry">重试</el-button>
    </section>
  </main>
</template>

<script lang="ts">
import { defineComponent } from 'vue'
import { loginDestination } from '../router'

export default defineComponent({
  data: () => ({ pending: false }),
  methods: {
    async retry() {
      this.pending = true
      try {
        await this.$router.replace(loginDestination(this.$route.query.redirect))
      } catch {
        // 验证仍失败时，守卫会回到此页。
      } finally {
        this.pending = false
      }
    },
  },
})
</script>
