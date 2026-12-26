<template>
  <div class="workspace" :class="{
    'menu-open': menuOpen,
    immersive: $route.name === 'practice',
    'workspace-stretch': $route.name === 'mistakes',
    'workspace-buddies': $route.name === 'study-buddies',
  }"
    :data-guide-step="guideState.activeStep" @keydown.esc="closeMenu">
    <div v-if="menuOpen" class="menu-shade" @click="menuOpen = false" />
    <div ref="sidebar" class="sidebar-container" :inert="narrow && !menuOpen ? '' : null" @keydown.tab="trapMenu">
      <button v-if="narrow && menuOpen" class="icon-button drawer-close" aria-label="关闭导航" @click="closeMenu">
        <AppIcon name="close" :size="20" />
      </button>
      <SideMenu :user="state.settings" :buddy-unread="buddyUnread" @navigate="navigateFromMenu" />
    </div>
    <div class="workspace-body" :inert="narrow && menuOpen ? '' : null">
      <header class="topbar">
        <div class="topbar-title">
          <button class="icon-button" ref="menuButton" :aria-expanded="menuOpen ? 'true' : 'false'" aria-label="打开或关闭导航"
            @click="menuOpen = !menuOpen">
            <AppIcon name="menu" />
          </button>
          <span>学习空间
            <em>/</em>
            <strong>{{ $route.meta.title }}</strong>
          </span>
        </div>
        <form class="top-search" @submit.prevent="search">
          <AppIcon name="search" :size="19" />
          <input v-model.trim="searchText" aria-label="搜索课程、资料或知识点"
            placeholder="搜索课程、资料或知识点" maxlength="100" />
        </form>
        <router-link to="/app/search" class="icon-button mobile-search" aria-label="打开搜索">
          <AppIcon name="search" :size="19" />
        </router-link>
        <DailyCheckIn v-if="state.account" :key="state.account.id" @encourage="encourage"
          @celebration-ended="dismissEncouragement" />
        <NotificationCenter />
        <router-link to="/app/settings" aria-label="打开个人设置">
          <UserAvatar :src="state.settings.avatar" :name="state.settings.name" :frame="state.settings.avatarFrame" :size="34" />
        </router-link>
      </header>
      <div class="demo-banner">
        <span><i class="dot cyan" /> 账号已登录</span>
        <span>课程、资料、题库、星图与问答由后端提供</span>
        <router-link to="/welcome">产品首页</router-link>
      </div>
      <p v-if="state.storageError" class="error-message" role="alert">
        浏览器无法保存界面偏好，学习数据以服务器为准。
      </p>
      <main class="workspace-content" :aria-busy="navigation.pending ? 'true' : 'false'" :inert="navigation.overlayVisible || navigation.overlayLeaving ? '' : null
        ">
        <transition name="page-view" mode="out-in" :css="allowMotion" @after-enter="workspaceReady">
          <router-view :key="$route.path" v-page-reveal class="route-page" :data-route-path="$route.fullPath" />
        </transition>
      </main>
    </div>
    <span class="tw-sr-only" role="status">{{ buddyUnread ? buddyUnread + " 条未读搭子消息" : "" }}</span>
    <nav class="mobile-nav" aria-label="手机主导航" :inert="menuOpen ? '' : null">
      <router-link v-for="item in mobileItems" :key="item.path" :to="item.path" :class="{ active: isActive(item.key) }"
        @click.native="navigateFromMenu(item.key)">
        <span class="mobile-nav-icon">
          <AppIcon :name="item.icon" />
          <BuddyUnreadBadge v-if="item.key === 'study-buddies'" class="mobile-nav-unread" :count="buddyUnread" />
        </span>
        <span>{{ item.label }}</span>
      </router-link>
    </nav>
    <WorkspaceGuide v-if="state.account" v-show="!menuOpen" :key="state.account.id" :account-id="state.account.id"
      :check-in-encouragement="encouragement" />
    <GuideTargetHint v-if="state.account" :step="guideState.activeStep" :request="guideState.targetRequest"
      :blocked="menuOpen || navigation.pending || navigation.overlayVisible || navigation.overlayLeaving" />
  </div>
</template>
<script lang="ts">
import { createComponentRuntime } from "../utils/componentRuntime";
import { defineComponent } from "vue";
import SideMenu from "../components/SideMenu.vue";
import BuddyUnreadBadge from "../components/BuddyUnreadBadge.vue";
import UserAvatar from "../components/UserAvatar.vue";
import NotificationCenter from "../components/NotificationCenter.vue";
import DailyCheckIn from "../components/DailyCheckIn.vue";
import WorkspaceGuide from "../components/WorkspaceGuide.vue";
import GuideTargetHint from "../components/GuideTargetHint.vue";
import { state, notify } from "../store";
import { guideState } from "../services/workspace-guide";
import { learningEvents } from "../services/learning";
import { notificationState } from "../services/notifications";
import { navigation, revealPage } from "../utils/navigation";
import { motionAllowed } from "../utils/motion";
const runtime = createComponentRuntime<{
  onResize: () => void;
  encouragementTimer: number;
}>();

const refs = (component: { $refs: unknown }) => component.$refs as {
  menuButton?: HTMLButtonElement;
  sidebar: HTMLElement;
};

export default defineComponent({
  name: "Workspace",
  components: { SideMenu, BuddyUnreadBadge, UserAvatar, NotificationCenter, WorkspaceGuide, GuideTargetHint, DailyCheckIn },
  data: () => ({
    state,
    navigation,
    guideState,
    menuOpen: false,
    narrow: window.innerWidth < 1200,
    searchText: "",
    encouragement: "",
    mobileItems: [
      { key: "overview", path: "/app/overview", label: "总览", icon: "home" },
      { key: "courses", path: "/app/courses", label: "课程", icon: "book" },
      { key: "studio", path: "/app/studio", label: "研习室", icon: "graph" },
      { key: "practice", path: "/app/practice", label: "练习", icon: "edit" },
      { key: "study-buddies", path: "/app/buddies", label: "学习搭子", icon: "people" },
      {
        key: "settings",
        path: "/app/settings",
        label: "我的",
        icon: "settings",
      },
    ],
  }),
  computed: {
    buddyUnread() {
      return notificationState.buddyUnread.count;
    },
    allowMotion() {
      return motionAllowed();
    },
  },
  mounted() {
    runtime(this).onResize = () => {
      this.narrow = window.innerWidth < 1200;
      if (!this.narrow) this.menuOpen = false;
    };
    window.addEventListener("resize", runtime(this).onResize);
  },
  beforeDestroy() {
    window.removeEventListener("resize", runtime(this).onResize);
    window.clearTimeout(runtime(this).encouragementTimer);
    document.body.style.overflow = "";
  },
  methods: {
    notify,
    navigateFromMenu(key?: string) {
      this.menuOpen = false;
      if (key === "study-buddies" && this.$route.name === key) learningEvents.$emit("show-buddy-chat");
    },
    encourage(message: string) {
      window.clearTimeout(runtime(this).encouragementTimer);
      this.encouragement = message;
    },
    dismissEncouragement() {
      window.clearTimeout(runtime(this).encouragementTimer);
      runtime(this).encouragementTimer = window.setTimeout(() => { this.encouragement = ""; }, 12000);
    },
    workspaceReady(element) {
      revealPage(element.dataset.routePath, "workspace");
    },
    closeMenu() {
      if (!this.menuOpen) return;
      this.menuOpen = false;
      this.$nextTick(() => {
        if (refs(this).menuButton) refs(this).menuButton.focus();
      });
    },
    trapMenu(event) {
      if (!this.menuOpen || !this.narrow) return;
      const elements = refs(this).sidebar.querySelectorAll<HTMLElement>("a[href], button");
      const first = elements[0],
        last = elements[elements.length - 1];
      if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first.focus();
      }
    },
    isActive(key) {
      return (
        key === this.$route.name ||
        (key === "courses" && this.$route.name === "course") ||
        (key === "practice" && this.$route.name === "mistakes")
      );
    },
    search() {
      if (!this.searchText || (this.$route.name === "workspace-search" &&
        this.$route.query.q === this.searchText)) return;
      this.$router.push({
        name: "workspace-search",
        query: { q: this.searchText },
      });
    },
  },
  watch: {
    "state.account.id"() {
      this.encourage("");
    },
    menuOpen(open) {
      document.body.style.overflow = open && this.narrow ? "hidden" : "";
      if (open && this.narrow)
        this.$nextTick(() => {
          const first = refs(this).sidebar.querySelector("button");
          if (first) first.focus();
        });
    },
    $route: {
      immediate: true,
      handler() {
        this.menuOpen = false;
        if (this.$route.name === "workspace-search")
          this.searchText = typeof this.$route.query.q === "string" ? this.$route.query.q : "";
      },
    },
  },
});
</script>

<style scoped>
/* 本组件的布局、状态、动效与响应式样式。 */
.drawer-close {
  @apply tw-absolute;
  top: 2px;
  right: 4px;
  z-index: 1;
}
.workspace {
  min-height: 100dvh;
  background: theme('colors.canvas') url("/assets/workspace.png") center top / cover fixed;
}
.sidebar-container {
  @apply tw-fixed;
  z-index: 35;
  inset: 0 auto 0 0;
  width: 236px;
}
.workspace-body {
  margin-left: 236px;
  min-height: 100dvh;
}
.topbar {
  height: 64px;
  background: #092032bc;
  border-bottom: 1px solid #122d42;
  @apply tw-flex tw-items-center;
  @apply tw-gap-[18px];
  padding: 0 26px;
}
.topbar .topbar-title {
  @apply tw-flex tw-items-center;
  @apply tw-gap-[12px];
  flex: 1;
  min-width: 0;
  font-size: 14px;
  color: #a5c8e7;
}
.topbar .topbar-title em {
  font-style: normal;
  padding: 0 10px;
  color: #468bb8;
}
.topbar .topbar-title strong {
  color: #e6f2ff;
  @apply tw-font-medium;
}
.topbar .topbar-title .icon-button {
  @apply tw-hidden;
}
.top-search {
  @apply tw-flex tw-items-center;
  @apply tw-gap-[10px];
  border: 1px solid #39729a;
  @apply tw-rounded-[22px];
  padding: 6px 14px;
  width: 300px;
}
.top-search input {
  background: none;
  border: 0;
  outline: 0;
  @apply tw-w-full;
  color: #c4dcef;
  font-size: 12px;
}
.demo-banner {
  min-height: 28px;
  @apply tw-flex tw-items-center;
  @apply tw-gap-[14px];
  padding: 4px 28px;
  color: #7da5c7;
  background: #071c2c;
  font-size: 10px;
}
.demo-banner > span:first-child {
  @apply tw-inline-flex tw-items-center;
  @apply tw-gap-[6px];
  color: #a0c1db;
}
.demo-banner a {
  margin-left: auto;
  color: #5eabdc;
}
.workspace-content {
  padding: 26px 28px 48px;
  max-width: 1800px;
  margin: 0 auto;
}
.workspace-stretch .workspace-body,
.workspace-stretch .workspace-content {
  @apply tw-flex tw-flex-col;
}
.workspace-stretch .workspace-content {
  flex: 1;
  @apply tw-w-full;
}
.mobile-nav,
.mobile-search,
.menu-shade {
  @apply tw-hidden;
}
@media (min-width: 1600px) {
  .workspace-content {
    padding: 32px;
  }
}
@media (max-width: 1390px) and (min-width: 1200px) {
  .sidebar-container {
    width: 215px;
  }
  .workspace-body {
    margin-left: 215px;
  }
  .workspace-content {
    padding: 23px 20px 40px;
  }
}
@media (max-width: 1199px) {
  .sidebar-container {
    transform: translateX(-100%);
    transition: transform 0.22s;
    z-index: 60;
    width: 236px;
  }
  .workspace-body {
    margin-left: 0;
  }
  .menu-open .sidebar-container {
    transform: translateX(0);
  }
  .menu-open .menu-shade {
    @apply tw-block tw-fixed;
    inset: 0;
    z-index: 55;
    background: #010b15b8;
  }
  .topbar .topbar-title .icon-button {
    @apply tw-inline-flex;
  }
}
@media (max-width: 767px) {
  .topbar {
    height: 58px;
    padding: 0 12px;
    @apply tw-gap-[7px];
  }
  .topbar .topbar-title {
    @apply tw-gap-[2px];
    font-size: 14px;
  }
  .topbar .topbar-title > span {
    color: transparent;
    font-size: 0;
    min-width: 0;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .topbar .topbar-title > span em {
    @apply tw-hidden;
  }
  .topbar .topbar-title > span strong {
    font-size: 14px;
    color: #d8eaff;
  }
  .top-search {
    @apply tw-hidden;
  }
  .mobile-search {
    @apply tw-inline-flex;
  }
  .demo-banner {
    padding: 5px 16px;
    font-size: 9px;
    @apply tw-gap-[10px];
  }
  .demo-banner > span:nth-child(2) {
    @apply tw-hidden;
  }
  .workspace-content {
    padding: 22px 15px calc(90px + env(safe-area-inset-bottom));
  }
  .workspace-buddies .workspace-content {
    padding-bottom: calc(156px + env(safe-area-inset-bottom));
  }
  .mobile-nav {
    @apply tw-flex tw-fixed;
    bottom: 0;
    left: 0;
    right: 0;
    z-index: 40;
    border-top: 1px solid #1e465e;
    background: #071d2ff5;
    backdrop-filter: blur(18px);
    padding: 8px 4px calc(8px + env(safe-area-inset-bottom));
  }
  .mobile-nav > a {
    flex: 1;
    min-height: 46px;
    @apply tw-flex tw-items-center tw-flex-col tw-justify-center;
    @apply tw-gap-[3px];
    color: #7ea4c4;
    font-size: 10px;
  }
  .mobile-nav > a.active {
    color: #39d7ff;
  }
  .mobile-nav-icon { @apply tw-relative tw-inline-flex; }
  .mobile-nav-unread { @apply tw-absolute; top: -4px; left: calc(100% - 8px); }
  .mobile-nav > a.active .app-icon {
    filter: drop-shadow(0 0 6px #00b5ff60);
  }
  .workspace.immersive .mobile-nav {
    @apply tw-hidden;
  }
  .workspace.immersive .workspace-content {
    padding-bottom: calc(24px + env(safe-area-inset-bottom));
  }
}
.page-view-enter-active {
  transition: opacity 0.28s ease-out, transform 0.28s cubic-bezier(0.2, 0.75, 0.25, 1);
}
.page-view-leave-active {
  transition: opacity 0.14s ease, transform 0.14s ease;
  @apply tw-pointer-events-none;
}
.page-view-enter {
  opacity: 0;
  transform: translateY(9px);
}
.page-view-leave-to {
  opacity: 0;
  transform: translateY(-4px);
}
.route-page {
  @apply tw-min-w-0;
}
@media (max-width: 767px) {
  .page-view-enter {
    transform: translateY(6px);
  }
}
</style>
.workspace[data-guide-step="course"] ::v-deep [data-guide-target="course"],
.workspace[data-guide-step="material"] ::v-deep [data-guide-target="material"],
.workspace[data-guide-step="answer"] ::v-deep [data-guide-target="answer"],
.workspace[data-guide-step="source"] ::v-deep [data-guide-target="source"] {
  outline: 2px solid #ffc162;
  outline-offset: 3px;
}
