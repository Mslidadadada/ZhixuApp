<template>
  <div>
    <header class="page-heading">
      <div>
        <h1>搜索结果</h1>
      </div>
    </header>
    <section class="panel tw-p-5">
      <form class="tw-mb-4 tw-flex tw-flex-wrap tw-items-center tw-gap-2" role="search" @submit.prevent="search">
        <input v-model.trim="searchText" class="input tw-min-w-0 tw-flex-1" type="search"
          aria-label="搜索关键词" placeholder="搜索课程、资料或知识点" maxlength="100" />
        <button class="button primary" :disabled="!searchText">搜索</button>
      </form>
      <p v-if="loading" role="status">正在搜索…</p>
      <div v-else-if="error" class="error-message" role="alert">
        {{ error }}
        <button class="text-button" @click="load">重试</button>
      </div>
      <p v-else-if="!keyword">请输入课程名称、资料文件名或知识点名称。</p>
      <p v-else-if="!results.length">没有找到匹配的课程、资料或知识点。</p>
      <template v-else>
        <ul class="tw-space-y-2">
          <li v-for="item in results" :key="item.kind + ':' + item.courseId + ':' + item.id">
            <router-link :to="destination(item)"
              class="tw-flex tw-flex-wrap tw-items-center tw-gap-x-3 tw-gap-y-1 tw-break-all tw-rounded-md tw-p-2 hover:tw-bg-white/5 focus-visible:tw-outline">
              <span class="badge">{{ labels[item.kind] }}</span>
              <strong>{{ item.name }}</strong>
              <span v-if="item.kind !== 'course'" class="small muted">{{ item.courseName }}</span>
            </router-link>
          </li>
        </ul>
        <div v-if="total > pageSize" class="tw-mt-4 tw-flex tw-flex-wrap tw-items-center tw-gap-3">
          <button class="button secondary" :disabled="!offset" @click="changePage(-1)">上一页</button>
          <span>{{ offset + 1 }}–{{ offset + results.length }} / {{ total }} 条</span>
          <button class="button secondary" :disabled="offset + results.length >= total"
            @click="changePage(1)">下一页</button>
        </div>
      </template>
    </section>
  </div>
</template>

<script lang="ts">
import { defineComponent } from "vue";
import type { Page } from "../types/domain";
import { request } from "../services/api";
import { accountScope } from "../services/courses";

interface SearchItem {
  kind: "course" | "material" | "node";
  id: string;
  name: string;
  courseId: string;
  courseName: string;
}

export default defineComponent({
  name: "WorkspaceSearch",
  data: () => ({
    labels: { course: "课程", material: "资料", node: "知识点" },
    results: [] as SearchItem[],
    searchText: "",
    pageSize: 20,
    offset: 0,
    total: 0,
    loading: false,
    error: "",
    revision: 0,
  }),
  computed: {
    keyword(): string {
      const query = this.$route.query.q;
      return typeof query === "string" ? query.trim().slice(0, 100) : "";
    },
  },
  watch: {
    keyword: {
      immediate: true,
      handler() {
        this.searchText = this.keyword;
        this.offset = 0;
        this.load();
      },
    },
  },
  beforeDestroy() {
    this.revision++;
  },
  methods: {
    search() {
      if (!this.searchText) return;
      if (this.searchText === this.keyword) {
        this.offset = 0;
        this.load();
        return;
      }
      this.$router.push({ name: "workspace-search", query: { q: this.searchText } }).catch(() => {});
    },
    destination(item: SearchItem) {
      if (item.kind === "course") return { name: "course", params: { id: item.id } };
      if (item.kind === "material")
        return { name: "studio", query: { course: item.courseId, material: item.id } };
      return { name: "knowledge", query: { course: item.courseId, node: item.id } };
    },
    changePage(direction: number) {
      this.offset += direction * this.pageSize;
      this.load();
    },
    async load() {
      const revision = ++this.revision;
      const scope = accountScope();
      this.loading = Boolean(this.keyword);
      this.error = "";
      this.results = [];
      this.total = 0;
      if (!this.keyword) return;
      const query = new URLSearchParams({
        q: this.keyword, limit: String(this.pageSize), offset: String(this.offset),
      });
      try {
        const page = await request<Page<SearchItem>>("/workspace/search?" + query);
        if (revision !== this.revision || scope !== accountScope()) return;
        if (!page.items.length && this.offset > 0) {
          this.offset = Math.max(0, Math.ceil(page.total / this.pageSize) - 1) * this.pageSize;
          return this.load();
        }
        this.results = page.items;
        this.total = page.total;
      } catch (error) {
        if (revision === this.revision) this.error = error.message;
      } finally {
        if (revision === this.revision) this.loading = false;
      }
    },
  },
});
</script>
