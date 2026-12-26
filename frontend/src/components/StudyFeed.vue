<template>
  <div class="feed-layout">
    <section class="panel feed-panel" aria-labelledby="publish-study-post">
      <div class="tw-flex tw-flex-wrap tw-items-center tw-justify-between tw-gap-2">
        <h2 id="publish-study-post">发布学习动态</h2>
        <button type="button" class="button secondary" aria-controls="study-feed-form"
          :aria-expanded="composerOpen ? 'true' : 'false'" :disabled="publishing"
          @click="composerOpen = !composerOpen">{{ composerOpen ? "收起" : "写动态" }}</button>
      </div>
      <p class="muted small">你的动态仅本人和已确认的学习搭子可见。</p>
      <form id="study-feed-form" v-show="composerOpen" class="feed-form" @submit.prevent="publish">
        <label class="field-label" for="feed-kind">动态类型</label>
        <select id="feed-kind" v-model="draft.kind" class="input" :disabled="publishing">
          <option value="note">学习笔记</option>
          <option value="help">错题求助</option>
        </select>
        <label class="field-label" for="feed-title">标题</label>
        <input id="feed-title" v-model="draft.title" class="input" maxlength="80" :disabled="publishing" required
          :placeholder="draft.kind === 'note' ? '今天学到了什么？' : '你卡在哪道题上？'" />
        <label class="field-label" for="feed-body">正文</label>
        <textarea id="feed-body" v-model="draft.body" class="input feed-text" rows="5" maxlength="2000"
          :disabled="publishing" required :placeholder="draft.kind === 'note'
            ? '记下一个知识点、解题方法或复习心得。' : '写下题目、你的做法，以及还没理解的步骤。'" />
        <div class="tw-flex tw-flex-wrap tw-items-center tw-justify-between tw-gap-2">
          <span class="small muted">{{ Array.from(draft.body).length }} / 2000</span>
          <button type="submit" class="button primary" :disabled="publishing || loading || !draft.title.trim() || !draft.body.trim()">
            {{ publishing ? "正在发布…" : "发布动态" }}
          </button>
        </div>
      </form>
      <p v-if="publishError" class="error-message" role="alert">{{ publishError }}</p>
      <p v-if="message" class="small tw-text-cyan-200" role="status">{{ message }}</p>
    </section>

    <section class="panel feed-panel" aria-labelledby="study-feed-heading">
      <div class="tw-flex tw-flex-wrap tw-items-baseline tw-justify-between tw-gap-2">
        <h2 id="study-feed-heading">动态广场</h2>
        <button type="button" class="text-button" :disabled="loading || !!busyPost || publishing" @click="load()">刷新动态</button>
      </div>
      <p v-if="loading && !items.length" class="small muted" role="status">正在读取动态…</p>
      <p v-if="loadError" class="error-message" role="alert">{{ loadError }}</p>
      <p v-if="actionError" class="error-message" role="alert">{{ actionError }}</p>
      <p v-if="!loading && !loadError && !items.length" class="small muted">
        还没有动态。可以先分享一篇学习笔记，或请搭子帮你看看一道错题。
      </p>
      <article v-for="post in items" :key="post.id" class="feed-post">
        <header class="tw-flex tw-flex-wrap tw-items-center tw-gap-x-3 tw-gap-y-2">
          <UserAvatar :name="post.author" :frame="post.avatarFrame" :size="28" />
          <strong class="tw-break-words">{{ post.author }}<small v-if="post.mine" class="muted">（我）</small></strong>
          <time class="small muted" :datetime="post.createdAt">{{ formatTime(post.createdAt) }}</time>
          <span class="feed-kind" :class="{ help: post.kind === 'help' }">{{ post.kind === "help" ? "错题求助" : "学习笔记" }}</span>
        </header>
        <h3>{{ post.title }}</h3>
        <p class="feed-body">{{ post.body }}</p>
        <footer class="tw-flex tw-flex-wrap tw-items-center tw-justify-between tw-gap-2">
          <span v-if="post.mine" class="feed-like muted"><AppIcon name="heart" :size="16" /> {{ post.likeCount }} 个赞</span>
          <button v-else type="button" class="button secondary feed-like" :class="{ liked: post.liked }"
            :aria-pressed="post.liked ? 'true' : 'false'" :disabled="loading || !!busyPost" @click="toggleLike(post)">
            <AppIcon name="heart" :size="16" /> {{ post.liked ? "取消点赞" : "点赞" }} <span>{{ post.likeCount }}</span>
          </button>
          <button v-if="post.mine" type="button" class="text-button" :disabled="loading || !!busyPost"
            @click="selectRemoval(post)">删除动态</button>
        </footer>
      </article>
      <button v-if="nextCursor" type="button" class="button secondary tw-mt-4" :disabled="loading || !!busyPost || publishing"
        @click="load(nextCursor)">{{ loading ? "正在读取…" : "加载更多动态" }}</button>
    </section>
    <AppModal v-if="removal" title="删除这条动态？" @close="closeRemoval">
      <p>确认删除「{{ removal.title }}」及它收到的点赞。</p>
      <p v-if="actionError" class="error-message" role="alert">{{ actionError }}</p>
      <div class="tw-flex tw-flex-wrap tw-justify-end tw-gap-2">
        <button type="button" class="button secondary" :disabled="!!busyPost" @click="closeRemoval">返回</button>
        <button type="button" class="button danger" :disabled="!!busyPost" @click="remove">确认删除</button>
      </div>
    </AppModal>
  </div>
</template>

<script lang="ts">
import { defineComponent } from "vue";
import AppModal from "./AppModal.vue";
import UserAvatar from "./UserAvatar.vue";
import { deleteStudyPost, getStudyFeed, likeStudyPost, publishStudyPost, type FeedDraft, type FeedPost }
  from "../services/learning";

const postTime = new Intl.DateTimeFormat("zh-CN", {
  timeZone: "Asia/Shanghai", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit",
});

export default defineComponent({
  name: "StudyFeed",
  components: { AppModal, UserAvatar },
  data: () => ({
    draft: { kind: "note", title: "", body: "" } as FeedDraft,
    items: [] as FeedPost[], nextCursor: "", removal: null as FeedPost | null,
    composerOpen: !window.matchMedia("(max-width: 920px)").matches,
    active: true, loading: false, publishing: false, busyPost: "",
    loadError: "", publishError: "", actionError: "", message: "",
  }),
  mounted() {
    void this.load();
  },
  beforeDestroy() {
    this.active = false;
  },
  methods: {
    formatTime(value: string) {
      return postTime.format(new Date(value));
    },
    async load(before = "") {
      if (this.loading) return;
      this.loading = true;
      this.loadError = "";
      try {
        const result = await getStudyFeed(before);
        if (!this.active) return;
        this.items = before ? [...this.items, ...result.items] : result.items;
        this.nextCursor = result.nextCursor || "";
      } catch (error) {
        if (this.active && error.name !== "AbortError") this.loadError = error.message || "读取动态失败。";
      } finally {
        if (this.active) this.loading = false;
      }
    },
    async publish() {
      const title = this.draft.title.trim();
      const body = this.draft.body.trim();
      if (this.publishing || this.loading || !title || !body) return;
      this.publishing = true;
      this.message = "";
      this.publishError = "";
      try {
        const item = await publishStudyPost({ kind: this.draft.kind, title, body });
        if (!this.active) return;
        this.items.unshift(item);
        this.draft.title = "";
        this.draft.body = "";
        this.message = "动态已发布。";
      } catch (error) {
        if (this.active && error.name !== "AbortError") this.publishError = error.message || "发布失败，请重试。";
      } finally {
        if (this.active) this.publishing = false;
      }
    },
    async changePost(post: FeedPost, action: () => Promise<void>) {
      if (this.busyPost) return;
      this.busyPost = post.id;
      this.actionError = "";
      try {
        await action();
      } catch (error) {
        if (this.active && error.name !== "AbortError") this.actionError = error.message || "动态操作失败，请重试。";
      } finally {
        if (this.active) this.busyPost = "";
      }
    },
    toggleLike(post: FeedPost) {
      return this.changePost(post, async () => {
        const result = await likeStudyPost(post.id, !post.liked);
        if (this.active) Object.assign(post, result);
      });
    },
    selectRemoval(post: FeedPost) {
      this.actionError = "";
      this.removal = post;
    },
    closeRemoval() {
      if (this.busyPost) return;
      this.actionError = "";
      this.removal = null;
    },
    remove() {
      const item = this.removal;
      if (!item) return;
      return this.changePost(item, async () => {
        await deleteStudyPost(item.id);
        if (!this.active) return;
        this.removal = null;
        if (this.nextCursor === item.id) await this.load();
        else this.items = this.items.filter(post => post.id !== item.id);
      });
    },
  },
});
</script>

<style scoped>
.feed-layout { @apply tw-grid tw-items-start tw-gap-4; grid-template-columns: minmax(240px, .6fr) minmax(0, 1fr); }
.feed-panel { padding: clamp(14px, 3vw, 24px); min-width: 0; }
.feed-panel h2 { @apply tw-my-0 tw-text-lg; }
.feed-form { @apply tw-grid tw-gap-2; }
.feed-form .field-label { margin: 4px 0 0; }
.feed-text { @apply tw-w-full; min-height: 116px; resize: vertical; }
.feed-post { @apply tw-mt-4 tw-border-t tw-border-panel-border tw-pt-4; }
.feed-post h3 { @apply tw-mb-2 tw-mt-4 tw-text-lg; overflow-wrap: anywhere; }
.feed-body { @apply tw-mt-0 tw-whitespace-pre-wrap; overflow-wrap: anywhere; }
.feed-kind { @apply tw-rounded tw-px-2 tw-py-1 tw-text-xs; color: #b5f8ef; background: #143b48; }
.feed-kind.help { color: #ffe1a4; background: #352c21; }
.feed-like { @apply tw-inline-flex tw-items-center tw-gap-1 tw-text-sm; }
.feed-like.liked { color: #ffd2df; border-color: #a6647a; }
.feed-like.liked svg { fill: #883d57; }
@media (max-width: 920px) {
  .feed-layout { grid-template-columns: minmax(0, 1fr); }
}
</style>
