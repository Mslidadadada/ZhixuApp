<template>
  <main class="login-page">
    <PublicHeader>
      <BrandLogo />
      <router-link to="/welcome" class="text-button">返回产品首页
        <AppIcon name="arrow" :size="16" />
      </router-link>
    </PublicHeader>
    <div class="login-layout">
      <section class="login-art">
        <h1>每一次连接，都从这里开始</h1>
        <p>回到课程资料、练习与复习。</p>
        <BookStage :state="artState" />
        <div class="login-art-points">
          <span> <i class="dot cyan" />课程有序归档</span>
          <span> <i class="dot cyan" />学习持续积累</span>
          <span> <i class="dot amber" />每一步都有方向</span>
        </div>
      </section>
      <section class="panel login-card">
        <span class="eyebrow">欢迎回到你的学习空间</span>
        <h2>登录知序</h2>
        <p class="muted">使用已注册邮箱和密码登录你的学习空间。</p>
        <form @submit.prevent="submit">
          <label class="field-label" for="email">邮箱</label>
          <div class="input-with-icon" :class="{ focused: focused === 'email' }">
            <AppIcon name="mail" :size="18" />
            <input id="email" ref="email" v-model.trim="email" type="email" placeholder="输入注册邮箱" required
              :disabled="busy" autocomplete="email" enterkeyhint="next" @focus="focused = 'email'" @blur="focused = ''"
              @keydown.enter.prevent="focusPassword()" />
          </div>
          <label class="field-label" for="password">密码</label>
          <div class="input-with-icon" :class="{ focused: focused === 'password' }">
            <AppIcon name="lock" :size="18" />
            <input id="password" ref="password" v-model="password" :type="visible ? 'text' : 'password'"
              placeholder="输入密码" autocomplete="current-password" required :disabled="busy" enterkeyhint="go"
              @focus="focused = 'password'" @blur="focused = ''" />
            <button class="icon-button" type="button" :aria-label="visible ? '隐藏密码' : '显示密码'"
              :aria-pressed="visible ? 'true' : 'false'" @mousedown.prevent @click="visible = !visible">
              <AppIcon :name="visible ? 'eye-off' : 'eye'" :size="18" />
            </button>
          </div>
          <div class="login-options">
            <span class="muted small">密码仅保留在当前输入框中</span>
            <router-link :to="{ path: '/forgot-password', query: { redirect: $route.query.redirect } }" class="text-button">
              忘记密码？
            </router-link>
          </div>
          <p v-if="error" class="error-message" role="alert">{{ error }}</p>
          <button class="button primary full-width tw-w-full" type="submit" :disabled="busy">
            {{ busy ? "正在验证账号…" : "登录学习空间" }}
            <AppIcon name="arrow" :size="18" />
          </button>
        </form>
        <p class="login-note">
          <button class="text-button" type="button" :disabled="busy" @click="onlineExperience">
            打开在线示例空间（后端默认数据）
          </button>
        </p>
        <p class="login-note"> 
          还没有账号？
          <router-link to="/register" class="text-button">使用邮箱注册</router-link>
        </p>
      </section>
    </div>
  </main>
</template>
<script lang="ts">
import { defineComponent } from "vue";
import PublicHeader from "../components/PublicHeader.vue";
import BrandLogo from "../components/BrandLogo.vue";
import BookStage from "../components/BookStage.vue";
import { loginAccount, enterOnlineDemo } from "../services/auth";
export default defineComponent({
  name: "Login",
  components: { PublicHeader, BrandLogo, BookStage },
  data: () => ({
    email: "",
    password: "",
    visible: false,
    focused: "",
    error: "",
    busy: false,
  }),
  computed: {
    artState() {
      return this.focused === "email"
        ? "email"
        : this.focused === "password"
          ? this.visible
            ? "reveal"
            : "password"
          : "idle";
    },
  },
  mounted() {
    this.email =
      typeof this.$route.query.email === "string"
        ? this.$route.query.email
        : "";
    if (this.$route.query.reason === "connection")
      this.error = "暂时无法验证会话，请检查后端服务后重试。";
  },
  methods: {
    focusPassword() {
      (this.$refs.password as HTMLInputElement).focus();
    },
    async onlineExperience() {
      if (this.busy) return;
      this.busy = true;
      this.error = "";
      try {
        await enterOnlineDemo();
        await this.$router.push("/app/overview");
      } catch (error) {
        this.error = error.message;
      } finally {
        this.busy = false;
      }
    },
    async submit() {
      if (this.busy) return;
      this.error = "";
      if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(this.email)) {
        this.error = "请输入有效的邮箱地址。";
        return;
      }
      if (this.password.length < 8 || this.password.length > 128) {
        this.error = "密码长度应为 8～128 位。";
        return;
      }
      this.busy = true;
      try {
        await loginAccount(this.email, this.password);
        this.password = "";
        const redirect = this.$route.query.redirect;
        await this.$router.replace(
          typeof redirect === "string" && redirect.startsWith("/app/")
            ? redirect
            : "/app/overview",
        );
      } catch (error) {
        if (error.name !== "NavigationDuplicated")
          this.error = error.message || "登录失败，请重试。";
      } finally {
        this.busy = false;
      }
    },
  },
});
</script>

<style scoped>
/* 本组件的布局、状态、动效与响应式样式。 */
.login-page {
  min-height: 100dvh;
  background: radial-gradient(ellipse at 30% 40%, #0a3050, #031524 65%);
}
.login-layout {
  @apply tw-grid;
  grid-template-columns: 1.5fr 1fr;
  @apply tw-items-center;
  @apply tw-gap-[50px];
  max-width: 1380px;
  margin: 35px auto 0;
  padding: 30px 5% 70px;
}
.login-art {
  @apply tw-min-w-0;
}
.login-art h1 {
  font-size: 33px;
}
.login-art > p {
  color: #9cc7e7;
  letter-spacing: 3px;
}
.login-art .book-stage {
  margin: -20px auto -10px;
}
.login-art-points {
  @apply tw-flex tw-justify-center;
  @apply tw-gap-[22px];
  font-size: 12px;
  color: #8dbbda;
}
.login-art-points span {
  @apply tw-inline-flex tw-items-center;
  @apply tw-gap-[6px];
}
.login-card {
  padding: 34px;
  max-width: 440px;
  @apply tw-w-full tw-justify-self-end;
}
.login-card .eyebrow {
  color: #6ea9ce;
  font-size: 11px;
}
.login-card h2 {
  font-size: 26px;
  margin-bottom: 9px;
}
.login-card > .muted {
  font-size: 12px;
}
.login-card .login-options {
  @apply tw-flex tw-justify-between;
  @apply tw-gap-[8px];
  margin: 15px 0 22px;
}
.login-card .login-options .text-button {
  font-size: 11px;
}
.login-card .login-options .small {
  font-size: 10px;
}
.login-card .login-note {
  font-size: 10px;
  color: #7396b3;
  @apply tw-text-center;
  margin: 22px 0 0;
}
.login-divider {
  @apply tw-relative tw-text-center;
  font-size: 11px;
  color: #6287a6;
  margin: 22px 0;
}
.login-divider::before {
  content: "";
  @apply tw-absolute;
  top: 50%;
  left: 0;
  @apply tw-w-full;
  border-top: 1px solid #1a3b52;
}
.login-divider span {
  background: #0b2133;
  @apply tw-relative;
  padding: 0 15px;
}
@media (max-width: 1199px) {
  .login-layout {
    @apply tw-gap-[20px];
    grid-template-columns: 1.1fr 1fr;
  }
  .login-art h1 {
    font-size: 26px;
  }
  .login-art-points {
    @apply tw-gap-[12px];
    font-size: 10px;
  }
}
@media (max-width: 900px) and (min-width: 768px) {
  .login-art-points {
    @apply tw-flex-wrap;
  }
}
@media (max-width: 767px) {
  .login-layout {
    @apply tw-flex tw-flex-col;
    margin: 0 auto;
    padding: 5px 20px 40px;
    @apply tw-gap-[5px];
  }
  .login-art {
    @apply tw-w-full tw-text-center;
  }
  .login-art h1 {
    font-size: 24px;
    margin-top: 15px;
  }
  .login-art > p {
    font-size: 12px;
    letter-spacing: 1px;
  }
  .login-art .book-stage {
    max-width: 360px;
    margin: -40px auto -50px;
  }
  .login-art .login-art-points {
    @apply tw-hidden;
  }
  .login-card {
    padding: 24px;
    max-width: 450px;
    @apply tw-justify-self-center;
    margin-top: 0;
  }
  .login-card h2 {
    font-size: 24px;
  }
  .login-card .field-label {
    font-size: 13px;
  }
  .login-card .login-options {
    margin-bottom: 18px;
  }
  .login-page:focus-within .login-art .book-stage {
    @apply tw-hidden;
  }
}
@media (max-height: 600px) and (max-width: 767px) {
  .login-art {
    @apply tw-hidden;
  }
}
</style>
