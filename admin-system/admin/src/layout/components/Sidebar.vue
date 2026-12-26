<!-- Adapted from PanJiaChen/vue-element-admin 4.4.0 src/layout/components/Sidebar/index.vue (MIT). -->
<template>
  <aside class="sidebar">
    <router-link to="/dashboard" class="brand" aria-label="知序管理后台总览">
      <span class="brand-mark" aria-hidden="true"><i class="el-icon-reading" /></span>
      <span><strong>知序</strong><small>管理后台</small></span>
    </router-link>
    <nav class="sidebar-nav" aria-label="后台导航">
      <div class="scrollbar-wrapper">
        <el-menu
          :default-active="activeMenu"
          background-color="transparent"
          text-color="#c4cddd"
          active-text-color="#ffffff"
          :collapse-transition="false"
          mode="vertical"
        >
          <el-menu-item v-for="route in routes" :key="route.path" :index="route.path">
            <router-link :to="route.path" class="nav-link">
              <i :class="route.icon" aria-hidden="true" />
              <span>{{ route.title }}</span>
            </router-link>
          </el-menu-item>
        </el-menu>
      </div>
    </nav>
  </aside>
</template>

<script lang="ts">
import { defineComponent } from 'vue'
import { adminRoutes } from '../../router'

export default defineComponent({
  name: 'AdminSidebar',
  computed: {
    routes() {
      return adminRoutes
    },
    activeMenu(): string {
      const { meta, path } = this.$route
      if (meta?.activeMenu) return meta.activeMenu
      return path
    },
  },
})
</script>
