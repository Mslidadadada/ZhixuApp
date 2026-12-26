<!-- Adapted from PanJiaChen/vue-element-admin 4.4.0 src/layout/components/AppMain.vue (MIT). -->
<template>
  <main id="admin-content" class="app-main" tabindex="-1">
    <transition name="fade-transform" mode="out-in">
      <router-view :key="key" />
    </transition>
  </main>
</template>

<script lang="ts">
import { defineComponent } from 'vue'

export default defineComponent({
  name: 'AppMain',
  computed: {
    key(): string {
      return this.$route.path
    },
  },
})
</script>
