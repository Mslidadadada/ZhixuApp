<template>
  <section class="panel buddy-conversation" aria-labelledby="buddy-chat-heading">
    <header>
      <div class="conversation-person">
        <UserAvatar :src="buddy.avatar" :frame="buddy.avatarFrame" :name="buddy.name" :size="36" aria-hidden="true" />
        <h2 id="buddy-chat-heading">与 {{ buddy.name }} 聊天</h2>
      </div>
      <div class="conversation-actions">
        <button v-if="unreadCount" type="button" class="text-button tw-inline-flex tw-items-center tw-gap-1"
          @click="scrollEnd">查看最新 <BuddyUnreadBadge :count="unreadCount" /></button>
        <button type="button" class="text-button" @click="$emit('remove', buddy)">移除搭子</button>
      </div>
    </header>
    <div ref="thread" class="buddy-thread" role="region" aria-label="聊天记录" tabindex="0" @scroll.passive="markVisible">
      <button v-if="olderCursor" type="button" class="text-button earlier" :disabled="olderBusy" @click="earlier">
        {{ olderBusy ? "正在读取…" : "查看更早的消息" }}
      </button>
      <p v-if="loading" role="status" class="muted">正在读取聊天记录…</p>
      <p v-else-if="!items.length && !readError" class="muted">约个学习时间，或说说今天的学习目标。</p>
      <ol class="message-list" aria-label="对话消息">
        <li v-for="item in items" :key="item.id" :class="{ mine: item.mine }">
          <div v-if="item.id === unreadStartId" class="unread-divider">以下为新消息</div>
          <div class="message-row">
            <UserAvatar :src="item.mine ? profile.avatar : buddy.avatar"
              :frame="item.mine ? profile.avatarFrame : buddy.avatarFrame"
              :name="item.mine ? profile.name || '我' : buddy.name" :size="30" />
            <div class="message-content">
              <p>{{ item.text }}</p>
              <time :datetime="item.sentAt">{{ formatTime(item.sentAt) }}</time>
            </div>
          </div>
        </li>
      </ol>
    </div>
    <p v-if="readError" class="error-message" role="alert">
      {{ readError }} <button type="button" class="text-button" @click="refresh">重试</button>
    </p>
    <form class="buddy-compose" @submit.prevent="send">
      <label class="sr-only" for="buddy-message">消息</label>
      <textarea id="buddy-message" v-model="draft" class="input" rows="2" maxlength="500"
        placeholder="写下学习目标或发个提醒" :disabled="sending" />
      <div class="compose-actions">
        <button type="submit" class="button primary" :disabled="sending || !draft.trim()">
          {{ sending ? "正在发送…" : "发送" }}
        </button>
        <button type="button" class="text-button" :disabled="!!draft.trim() || sending" @click="suggest">
          填入学习提醒
        </button>
      </div>
    </form>
    <p v-if="sendError" class="error-message" role="alert">{{ sendError }}</p>
  </section>
</template>

<script lang="ts">
import { defineComponent, type PropType } from "vue";
import UserAvatar from "./UserAvatar.vue";
import BuddyUnreadBadge from "./BuddyUnreadBadge.vue";
import { getBuddyMessages, learningEvents, readBuddyMessages, sendBuddyMessage,
  type Buddy, type BuddyMessage } from "../services/learning";
import { refreshBuddyUnread } from "../services/notifications";
import { state } from "../store";

const dateFormat = new Intl.DateTimeFormat("zh-CN", {
  timeZone: "Asia/Shanghai", month: "numeric", day: "numeric", hour: "2-digit", minute: "2-digit",
});

export default defineComponent({
  name: "BuddyConversation",
  components: { UserAvatar, BuddyUnreadBadge },
  props: {
    buddy: { type: Object as PropType<Buddy>, required: true },
    unreadCount: { type: Number, default: 0 },
  },
  data: () => ({
    draft: "", items: [] as BuddyMessage[], olderCursor: null as string | null, unreadStartId: "",
    loading: true, reading: false, sending: false, olderBusy: false, markingRead: false,
    active: true, timer: 0, readError: "", sendError: "",
  }),
  computed: {
    profile() { return state.settings; },
  },
  mounted() {
    void this.refresh();
    this.timer = window.setInterval(this.refreshIfVisible, 4000);
    document.addEventListener("visibilitychange", this.refreshIfVisible);
    learningEvents.$on("buddy-messages-changed", this.refreshIfVisible);
  },
  beforeDestroy() {
    this.active = false;
    window.clearInterval(this.timer);
    document.removeEventListener("visibilitychange", this.refreshIfVisible);
    learningEvents.$off("buddy-messages-changed", this.refreshIfVisible);
  },
  methods: {
    formatTime(value: string) { return dateFormat.format(new Date(value)); },
    suggest() { this.draft = "一起学习吧！今天想完成哪项任务？"; },
    thread() { return this.$refs.thread as HTMLElement; },
    nearEnd() {
      const element = this.thread();
      return !!element && element.scrollHeight - element.scrollTop - element.clientHeight < 32;
    },
    refreshIfVisible() {
      if (!document.hidden) void this.refresh();
    },
    scrollEnd() {
      void this.$nextTick(() => {
        const element = this.thread();
        if (!this.active || !element) return;
        element.scrollTop = element.scrollHeight;
        void this.markVisible();
      });
    },
    async scrollToUnread() {
      await this.$nextTick();
      const element = this.thread();
      if (!this.active || !element) return;
      const divider = element.querySelector(".unread-divider");
      if (!divider) return;
      element.scrollTop += divider.getBoundingClientRect().top - element.getBoundingClientRect().top - 8;
      void this.markVisible();
    },
    async markVisible() {
      if (!this.active || this.markingRead || document.hidden || !this.nearEnd()) return;
      const latest = this.items.slice().reverse().find(item => !item.mine && item.unread);
      if (!latest) return;
      this.markingRead = true;
      try {
        await readBuddyMessages(this.buddy.id, latest.id);
        if (this.active) {
          const end = this.items.findIndex(item => item.id === latest.id);
          this.items.slice(0, end + 1).forEach(item => { if (item.unread) item.unread = false; });
        }
        void refreshBuddyUnread();
      } catch {
        // 下次刷新时会以服务端未读状态重试。
      } finally {
        this.markingRead = false;
      }
    },
    append(items: BuddyMessage[]) {
      const messages = new Map(this.items.map(item => [item.id, item]));
      items.forEach(item => messages.set(item.id, item));
      this.items = [...messages.values()].sort((first, second) =>
        Date.parse(first.sentAt) - Date.parse(second.sentAt) || first.sentAt.localeCompare(second.sentAt) || first.id.localeCompare(second.id));
    },
    async refresh() {
      if (this.reading) return;
      this.reading = true;
      try {
        const page = await getBuddyMessages(this.buddy.id);
        if (!this.active) return;
        const initial = this.loading;
        const atEnd = this.nearEnd();
        if (!this.items.length) this.olderCursor = page.olderCursor;
        this.append(page.items);
        if (initial || !atEnd) {
          const firstUnread = this.items.find(item => item.unread);
          if (firstUnread) this.unreadStartId = firstUnread.id;
        }
        this.readError = "";
        if (initial && this.unreadStartId) void this.scrollToUnread();
        else if (initial || atEnd) this.scrollEnd();
      } catch (error) {
        if (this.active && error.name !== "AbortError") this.readError = error.message || "聊天记录读取失败。";
      } finally {
        if (this.active) this.loading = this.reading = false;
      }
    },
    async earlier() {
      if (!this.olderCursor || this.olderBusy) return;
      this.olderBusy = true;
      try {
        const page = await getBuddyMessages(this.buddy.id, this.olderCursor);
        if (!this.active) return;
        const before = this.thread().scrollHeight;
        this.append(page.items);
        this.olderCursor = page.olderCursor;
        this.readError = "";
        await this.$nextTick();
        if (this.active) this.thread().scrollTop += this.thread().scrollHeight - before;
      } catch (error) {
        if (this.active && error.name !== "AbortError") this.readError = error.message || "聊天记录读取失败。";
      } finally {
        if (this.active) this.olderBusy = false;
      }
    },
    async send() {
      if (this.sending || !this.draft.trim()) return;
      this.sending = true;
      this.sendError = "";
      try {
        const message = await sendBuddyMessage(this.buddy.id, this.draft.trim());
        if (!this.active) return;
        this.append([message]);
        this.draft = "";
        this.scrollEnd();
      } catch (error) {
        if (this.active && error.name !== "AbortError") this.sendError = error.message || "消息发送失败。";
      } finally {
        if (this.active) this.sending = false;
      }
    },
  },
});
</script>

<style scoped>
.buddy-conversation { min-width: 0; padding: clamp(13px, 3vw, 22px); }
.buddy-conversation header, .compose-actions { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 7px; }
.conversation-person { @apply tw-flex tw-min-w-0 tw-items-center tw-gap-3 tw-pl-1; }
.conversation-actions { @apply tw-flex tw-flex-wrap tw-items-center tw-gap-x-3; }
.buddy-conversation h2 { margin: 0; font-size: 19px; overflow-wrap: anywhere; }
.buddy-thread { background: #0b2234; border: 1px solid theme("colors.panel-border"); border-radius: 6px;
  height: clamp(210px, 43vh, 455px); overflow-y: auto; padding: 12px; margin: 13px 0; }
.earlier { display: block; margin: 0 auto 8px; }
.message-list { display: grid; gap: 10px; list-style: none; padding: 0; margin: 0; }
.message-list li { @apply tw-min-w-0; }
.message-row { @apply tw-flex tw-min-w-0 tw-items-start tw-gap-2.5;
  width: fit-content; max-width: min(90%, 48ch); }
.mine .message-row { margin-left: auto; flex-direction: row-reverse; }
.unread-divider { @apply tw-mb-3 tw-flex tw-items-center tw-gap-2 tw-text-xs tw-text-muted; }
.unread-divider::before, .unread-divider::after {
  content: ""; height: 1px; flex: 1; background: theme("colors.panel-border");
}
.message-content { @apply tw-flex tw-min-w-0 tw-flex-col tw-items-start; }
.mine .message-content { @apply tw-items-end; }
.message-content p {
  width: fit-content;
  max-width: 100%;
  box-sizing: border-box;
  margin: 0;
  padding: 6px 10px;
  background: #19344a;
  color: #e2eff7;
  border-radius: 7px;
  overflow-wrap: anywhere;
  white-space: pre-wrap;
}
.mine .message-content p { background: #12505d; }
.message-content time { color: theme("colors.muted"); font-size: 11px; }
.buddy-compose textarea { width: 100%; }
.compose-actions { margin-top: 7px; justify-content: flex-start; gap: 12px; }
@media (max-width: 767px) {
  .compose-actions .button { scroll-margin-bottom: 145px; }
  .buddy-compose textarea { scroll-margin-bottom: 145px; }
}
</style>
