<template>
    <Landing />
</template>
<script lang="ts">
import { defineComponent } from "vue";
// 兼容旧入口。实际开屏和首页共用 Landing，开场交互在 ProductIntro 中维护。
import Landing from "./Landing.vue";
export default defineComponent({ name: "Splash", components: { Landing } });
</script>
