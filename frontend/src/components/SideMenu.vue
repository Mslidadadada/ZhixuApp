<template>
  <aside class="side-menu" aria-label="主导航">
    <header class="side-menu__top">
      <BrandLogo />
    </header>
    <nav class="side-menu__middle">
      <router-link v-for="item in items" :key="item.path" :to="item.path" class="menu-link"
        :class="{ selected: active(item.key) }" :aria-current="active(item.key) ? 'page' : null"
        @click.native="$emit('navigate', item.key)">
        <AppIcon :name="item.icon" :size="25" />
        <span class="menu-label">
          {{ item.label }}
          <BuddyUnreadBadge v-if="item.key === 'study-buddies'" :count="buddyUnread" />
        </span>
      </router-link>
    </nav>
    <footer class="side-menu__bottom">
      <router-link to="/app/settings" class="profile-link" @click.native="$emit('navigate')">
        <UserAvatar :src="user.avatar" :name="user.name" :frame="user.avatarFrame" :size="42" />
        <span>
          <strong>{{ user.name }}</strong>
          <small>{{ user.grade }} · {{ user.major }}</small>
        </span>
      </router-link>
      <router-link to="/app/settings" class="icon-button" aria-label="个人设置"
        :class="{ selected: $route.name === 'settings' }" @click.native="$emit('navigate')">
        <AppIcon name="settings" :size="20" />
      </router-link>
    </footer>
  </aside>
</template>
<script lang="ts">
import { defineComponent } from "vue";
import BrandLogo from './BrandLogo.vue'
import UserAvatar from './UserAvatar.vue'
import BuddyUnreadBadge from './BuddyUnreadBadge.vue'
export default defineComponent({
  name: 'SideMenu',
  components: { BrandLogo, UserAvatar, BuddyUnreadBadge },
  props: { user: { type: Object, required: true }, buddyUnread: { type: Number, default: 0 } },
  data: () => ({
    items: [
      { key: 'overview', path: '/app/overview', label: '学习总览', icon: 'home' },
      { key: 'courses', path: '/app/courses', label: '我的课程', icon: 'book' },
      { key: 'studio', path: '/app/studio', label: 'AI 研习室', icon: 'graph' },
      { key: 'knowledge', path: '/app/knowledge', label: '知识路线', icon: 'graph' },
      { key: 'practice', path: '/app/practice', label: '练习与错题', icon: 'edit' },
      { key: 'reports', path: '/app/reports', label: '学习报告', icon: 'chart' },
      { key: 'plan', path: '/app/plan', label: '复习计划', icon: 'calendar' },
      { key: 'achievements', path: '/app/achievements', label: '学习成就', icon: 'spark' },
      { key: 'study-buddies', path: '/app/buddies', label: '学习搭子', icon: 'people' },
      { key: 'review-coach', path: '/app/review-coach', label: 'AI 复习教练', icon: 'spark' }
    ]
  }),
  methods: {
    active(key) {
      return (
        key === this.$route.name ||
        (key === 'courses' && this.$route.name === 'course') ||
        (key === 'practice' && this.$route.name === 'mistakes')
      )
    }
  }
})
</script>
<style scoped>
.side-menu {
  @apply tw-flex tw-flex-col tw-h-full;
  background: linear-gradient(155deg, #081e30, #061827 70%);
  border-right: 1px solid #17374d;
}
.side-menu__top {
  padding: 28px 24px 38px;
  @apply tw-shrink-0;
}
.side-menu__middle {
  flex: 1;
  @apply tw-min-h-0;
  @apply tw-overflow-y-auto;
  padding: 0 8px;
}
.menu-link {
  height: 54px;
  margin-bottom: 10px;
  @apply tw-flex tw-items-center;
  @apply tw-gap-[22px];
  padding: 0 22px;
  @apply tw-rounded-[6px];
  color: #a9cbea;
  font-size: 17px;
  border-left: 2px solid transparent;
  text-decoration: none;
}
.menu-link:hover {
  background: #102e48;
  color: white;
}
.menu-link.selected {
  background: linear-gradient(90deg, #103e61, #163354);
  border-color: #14daff;
  color: #fff;
  @apply tw-font-semibold;
}
.menu-link.selected .app-icon {
  color: #2cdaff;
  filter: drop-shadow(0 0 5px #00aaff);
}
.menu-label { @apply tw-inline-flex tw-items-center tw-gap-1.5 tw-whitespace-nowrap; }
.side-menu__bottom {
  @apply tw-shrink-0 tw-flex tw-items-center;
  @apply tw-gap-[4px];
  padding: 24px 16px 28px;
}
.side-menu__bottom .profile-link {
  @apply tw-flex tw-items-center;
  @apply tw-gap-[12px];
  flex: 1;
  @apply tw-min-w-0;
  text-decoration: none;
}
.side-menu__bottom .profile-link > span:last-child {
  @apply tw-min-w-0;
}
.side-menu__bottom .profile-link strong {
  color: #edf5ff;
  @apply tw-block;
  font-size: 14px;
}
.side-menu__bottom .profile-link small {
  @apply tw-block;
  color: #9bbede;
  font-size: 11px;
  margin-top: 5px;
  @apply tw-overflow-hidden;
  text-overflow: ellipsis;
  @apply tw-whitespace-nowrap;
  max-width: 112px;
}
.side-menu__bottom .selected {
  color: #1ed6ff;
}
/* 本组件的布局、状态、动效与响应式样式。 */
.menu-link {
  transition: background 0.18s, color 0.18s, border-color 0.18s;
}
</style>
