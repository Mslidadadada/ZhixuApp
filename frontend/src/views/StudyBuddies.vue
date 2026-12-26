<template>
  <div>
    <header class="page-heading">
      <div>
        <h1>学习搭子</h1>
        <p>邀请同学一起学习，约定复习时间，分享进度。</p>
      </div>
    </header>
    <div class="tabs buddy-tabs" aria-label="学习搭子页面">
      <button type="button" :class="{ active: tab === 'chat' }" :aria-pressed="tab === 'chat' ? 'true' : 'false'"
        class="chat-tab" @click="showChats">
        搭子与聊天 <BuddyUnreadBadge :count="totalUnread" />
      </button>
      <button type="button" :class="{ active: tab === 'ranking' }" :aria-pressed="tab === 'ranking' ? 'true' : 'false'"
        @click="openRanking">学习排行榜</button>
      <button type="button" :class="{ active: tab === 'feed' }" :aria-pressed="tab === 'feed' ? 'true' : 'false'"
        @click="tab = 'feed'">动态广场</button>
    </div>

    <div v-if="tab === 'chat'" class="buddies-layout">
      <section class="panel buddy-list-panel">
        <div class="buddy-list-heading">
          <h2>我的搭子</h2>
          <button type="button" class="text-button" :disabled="loading" @click="loadBuddies()">刷新</button>
        </div>
        <p v-if="loading" class="muted small" role="status">正在读取搭子…</p>
        <p v-if="listError" class="error-message" role="alert">{{ listError }}</p>
        <p v-if="!loading && !buddies.length && !listError" class="muted small">分享你的搭子码，或输入同学的搭子码发送邀请。</p>
        <ul v-if="buddies.length" class="buddy-list">
          <li v-for="buddy in buddies" :key="buddy.id">
            <button v-if="buddy.status === 'accepted'" type="button" class="buddy-select"
              :aria-pressed="selectedId === buddy.id ? 'true' : 'false'" @click="selectBuddy(buddy)">
              <UserAvatar :src="buddy.avatar" :frame="buddy.avatarFrame" :name="buddy.name" :size="28" aria-hidden="true" />
              <span class="tw-min-w-0 tw-flex-1">{{ buddy.name }}</span>
              <span class="buddy-row-status">
                <BuddyUnreadBadge v-if="unreadCounts.get(buddy.id)" :count="unreadCounts.get(buddy.id)" />
                <small v-else>{{ selectedId === buddy.id ? "聊天中" : "打开聊天" }}</small>
              </span>
            </button>
            <template v-else>
              <strong>{{ buddy.name }}</strong>
              <small>{{ buddy.status === "incoming" ? "向你发来邀请" : "等待对方确认" }}</small>
              <div class="invite-actions">
                <button v-if="buddy.status === 'incoming'" type="button" class="button secondary" :disabled="busy"
                  @click="accept(buddy)">同意</button>
                <button type="button" class="text-button" :disabled="busy" @click="confirmRemoval = buddy">
                  {{ buddy.status === "incoming" ? "拒绝" : "取消邀请" }}
                </button>
              </div>
            </template>
          </li>
        </ul>
        <div class="buddy-invite">
          <h2>邀请搭子</h2>
          <label class="field-label" for="my-buddy-code">我的搭子码</label>
          <div class="buddy-code">
            <input id="my-buddy-code" ref="myCode" class="input" :value="code" readonly />
            <button type="button" class="button secondary" :disabled="!code" @click="copyCode">复制</button>
          </div>
          <form class="invite-form" @submit.prevent="invite">
            <label class="field-label" for="new-buddy-code">同学的搭子码</label>
            <input id="new-buddy-code" v-model.trim="inviteCode" class="input" placeholder="粘贴对方分享的搭子码"
              spellcheck="false" maxlength="50" :disabled="busy" required />
            <button class="button primary" :disabled="busy || !inviteCode.trim()">发送邀请</button>
          </form>
          <p v-if="actionMessage" class="small muted" role="status">{{ actionMessage }}</p>
          <p v-if="actionError" class="error-message" role="alert">{{ actionError }}</p>
        </div>
      </section>
      <BuddyConversation v-if="selected" :key="selected.id" :buddy="selected" :unread-count="unreadCounts.get(selected.id)"
        @remove="confirmRemoval = $event" />
      <section v-else class="panel buddy-list-panel buddy-placeholder">
        <AppIcon name="edit" :size="26" />
        <h2>搭子聊天</h2>
        <p class="muted">双方同意后，从「我的搭子」打开聊天。</p>
      </section>
    </div>

    <section v-else-if="tab === 'ranking'" class="panel ranking-panel" aria-labelledby="ranking-heading">
      <div class="buddy-list-heading">
        <h2 id="ranking-heading">学习排行榜</h2>
        <button type="button" class="text-button" :disabled="rankLoading" @click="loadRank">刷新榜单</button>
      </div>
      <div class="tabs buddy-tabs" aria-label="排行周期">
        <button v-for="period in periods" :key="period.id" type="button" :class="{ active: rankPeriod === period.id }"
          :aria-pressed="rankPeriod === period.id ? 'true' : 'false'" @click="changePeriod(period.id)">{{ period.label }}</button>
      </div>
      <p class="muted small">仅显示你和已确认的搭子。按学习天数、完成任务数、作答数依次排名，同分并列。</p>
      <p v-if="rankLoading" role="status">正在读取榜单…</p>
      <p v-else-if="rankError" role="alert" class="error-message">{{ rankError }}</p>
      <template v-else-if="ranking">
        <p class="small muted">{{ ranking.start }} 至 {{ ranking.end }}（北京时间）</p>
        <table class="ranking-table">
          <thead><tr><th scope="col">名次</th><th scope="col">同学</th><th scope="col">天数</th><th scope="col">任务</th><th scope="col">作答</th></tr></thead>
          <tbody>
            <tr v-for="row in ranking.items" :key="row.userId" :class="{ mine: row.mine }">
              <td>{{ row.rank }}</td><th scope="row">{{ row.name }}<small v-if="row.mine">（我）</small></th>
              <td>{{ row.learningDays }}</td><td>{{ row.completedTasks }}</td><td>{{ row.attempts }}</td>
            </tr>
          </tbody>
        </table>
      </template>
    </section>
    <StudyFeed v-else />

    <AppModal v-if="confirmRemoval" :title="confirmRemoval.status === 'accepted' ? '移除学习搭子？' : '移除这条邀请？'"
      @close="busy || (confirmRemoval = null)">
      <p v-if="confirmRemoval.status === 'accepted'">移除 {{ confirmRemoval.name }} 后，这段聊天记录会一起清除。</p>
      <p v-else>确认移除与 {{ confirmRemoval.name }} 的这条邀请。</p>
      <p v-if="actionError" class="error-message" role="alert">{{ actionError }}</p>
      <div class="modal-actions">
        <button type="button" class="button secondary" :disabled="busy" @click="confirmRemoval = null">返回</button>
        <button type="button" class="button danger" :disabled="busy" @click="remove">{{ busy ? "正在移除…" : "确认移除" }}</button>
      </div>
    </AppModal>
  </div>
</template>

<script lang="ts">
import { defineComponent } from "vue";
import AppModal from "../components/AppModal.vue";
import BuddyConversation from "../components/BuddyConversation.vue";
import BuddyUnreadBadge from "../components/BuddyUnreadBadge.vue";
import StudyFeed from "../components/StudyFeed.vue";
import UserAvatar from "../components/UserAvatar.vue";
import { acceptBuddy, getBuddies, getRanking, inviteBuddy, learningEvents, removeBuddy,
  type Buddy, type Ranking, type RankingPeriod } from "../services/learning";
import { notificationState, refreshBuddyUnread } from "../services/notifications";

const periods: Array<{ id: RankingPeriod; label: string }> = [
  { id: "day", label: "日榜" }, { id: "week", label: "周榜" }, { id: "month", label: "月榜" },
];

export default defineComponent({
  name: "StudyBuddies",
  components: { BuddyConversation, BuddyUnreadBadge, AppModal, StudyFeed, UserAvatar },
  data: () => ({
    code: "", inviteCode: "", buddies: [] as Buddy[], selectedId: "",
    tab: "chat", periods, rankPeriod: "week" as RankingPeriod, ranking: null as Ranking | null,
    active: true, timer: 0, listRevision: 0, rankRevision: 0,
    loading: true, rankLoading: false, busy: false,
    listError: "", actionError: "", actionMessage: "", rankError: "",
    confirmRemoval: null as Buddy | null,
  }),
  computed: {
    selected(): Buddy | undefined {
      return this.buddies.find(buddy => buddy.id === this.selectedId && buddy.status === "accepted");
    },
    unreadCounts() {
      return new Map(notificationState.buddyUnread.items.map(item => [item.buddyId, item.count]));
    },
    totalUnread() {
      return notificationState.buddyUnread.count;
    },
  },
  watch: {
    "$route.query.buddy"(id) {
      this.openChat(id);
    },
  },
  mounted() {
    this.openChat(this.$route.query.buddy);
    void this.loadBuddies();
    void refreshBuddyUnread();
    this.timer = window.setInterval(() => {
      if (!document.hidden && this.tab === "chat" && !this.busy && !this.loading) void this.loadBuddies(true);
    }, 12000);
    learningEvents.$on("check-in", this.refreshRanking);
    learningEvents.$on("show-buddy-chat", this.showChats);
  },
  beforeDestroy() {
    this.active = false;
    window.clearInterval(this.timer);
    learningEvents.$off("check-in", this.refreshRanking);
    learningEvents.$off("show-buddy-chat", this.showChats);
  },
  methods: {
    async loadBuddies(quiet = false) {
      const revision = ++this.listRevision;
      if (!quiet) this.loading = true;
      try {
        const result = await getBuddies();
        if (!this.active || revision !== this.listRevision) return;
        const hadSelection = !!this.selected;
        this.buddies = result.items;
        this.code = result.code;
        this.listError = "";
        if (!hadSelection && this.selected && this.tab === "chat") this.scrollToChat();
      } catch (error) {
        if (this.active && revision === this.listRevision && !quiet && error.name !== "AbortError")
          this.listError = error.message || "读取学习搭子失败。";
      } finally {
        if (this.active && revision === this.listRevision) this.loading = false;
      }
    },
    async copyCode() {
      try {
        await navigator.clipboard.writeText(this.code);
        this.actionMessage = "搭子码已复制。";
      } catch {
        const input = this.$refs.myCode as HTMLInputElement;
        input.focus();
        input.select();
        this.actionMessage = "搭子码已选中，可以复制分享。";
      }
    },
    selectBuddy(buddy: Buddy) {
      this.openChat(buddy.id);
    },
    showChats() {
      if (this.tab !== "chat") this.selectedId = "";
      this.tab = "chat";
    },
    openChat(id: unknown) {
      if (typeof id !== "string" || !/^[a-f0-9]{32}$/.test(id)) return;
      this.tab = "chat";
      this.selectedId = id;
      if (this.selected) this.scrollToChat();
    },
    scrollToChat() {
      if (window.matchMedia("(max-width: 760px)").matches)
        this.$nextTick(() => document.getElementById("buddy-chat-heading")?.scrollIntoView({ block: "start" }));
    },
    async changeBuddies(action: () => Promise<unknown>) {
      if (this.busy) return;
      this.busy = true;
      this.actionMessage = "";
      this.actionError = "";
      try {
        await action();
        if (this.active) await Promise.all([this.loadBuddies(), refreshBuddyUnread()]);
      } catch (error) {
        if (this.active && error.name !== "AbortError") this.actionError = error.message || "搭子更新失败。";
      } finally {
        if (this.active) this.busy = false;
      }
    },
    invite() {
      const code = this.inviteCode.trim().toLowerCase();
      if (!/^[a-f0-9]{32}$/.test(code)) {
        this.actionError = "请输入完整的 32 位搭子码。";
        return;
      }
      return this.changeBuddies(async () => {
        const buddy = await inviteBuddy(code);
        this.inviteCode = "";
        this.actionMessage = buddy.status === "incoming" ? "对方已向你发出邀请，可以直接同意。"
          : buddy.status === "accepted" ? "你们已经是学习搭子。" : "已发送邀请，等待对方同意。";
      });
    },
    accept(buddy: Buddy) {
      return this.changeBuddies(async () => {
        await acceptBuddy(buddy.id);
        this.selectedId = buddy.id;
        this.actionMessage = "已成为学习搭子。";
      });
    },
    remove() {
      const buddy = this.confirmRemoval;
      if (!buddy) return;
      return this.changeBuddies(async () => {
        await removeBuddy(buddy.id);
        if (this.selectedId === buddy.id) this.selectedId = "";
        this.confirmRemoval = null;
      });
    },
    openRanking() {
      this.tab = "ranking";
      void this.loadRank();
    },
    refreshRanking() {
      if (this.tab === "ranking") void this.loadRank();
    },
    changePeriod(period: RankingPeriod) {
      if (period === this.rankPeriod) return;
      this.rankPeriod = period;
      void this.loadRank();
    },
    async loadRank() {
      const revision = ++this.rankRevision;
      this.rankLoading = true;
      this.rankError = "";
      try {
        const result = await getRanking(this.rankPeriod);
        if (this.active && revision === this.rankRevision) this.ranking = result;
      } catch (error) {
        if (this.active && revision === this.rankRevision && error.name !== "AbortError")
          this.rankError = error.message || "榜单读取失败。";
      } finally {
        if (this.active && revision === this.rankRevision) this.rankLoading = false;
      }
    },
  },
});
</script>

<style scoped>
.buddy-tabs { flex-wrap: wrap; gap: 6px; margin-bottom: 15px; }
.buddies-layout { display: grid; grid-template-columns: minmax(235px, 315px) minmax(0, 1fr); gap: 16px; align-items: start; }
.buddy-list-panel, .ranking-panel { min-width: 0; padding: clamp(13px, 3vw, 23px); }
.buddy-list-panel h2, .ranking-panel h2 { margin: 0; font-size: 19px; }
.buddy-code, .invite-actions, .buddy-list-heading { display: flex; align-items: center; gap: 6px; }
.buddy-code .input { min-width: 0; }
.buddy-code button { flex: none; }
.invite-form > button { margin-top: 8px; }
.buddy-list-heading { justify-content: space-between; gap: 10px; padding-top: 14px; margin-top: 12px; border-top: 1px solid theme("colors.panel-border"); }
.ranking-panel .buddy-list-heading { margin: 0 0 12px; padding: 0; border: 0; }
.buddy-list { list-style: none; padding: 0; margin: 6px 0 0; }
.buddy-list li { display: grid; gap: 3px; padding: 8px 0; overflow-wrap: anywhere; }
.buddy-list li + li { border-top: 1px solid theme("colors.panel-border"); }
.buddy-list small { color: theme("colors.muted"); }
.buddy-select { display: flex; align-items: center; text-align: left; font-weight: 700; gap: 10px; width: 100%; padding: 7px 9px; border-radius: 5px; }
.buddy-select small { flex: none; font-weight: 400; }
.chat-tab { @apply tw-inline-flex tw-flex-none tw-items-center tw-gap-2; }
.buddy-row-status { @apply tw-inline-flex tw-flex-none tw-items-center tw-justify-end; min-width: 4em; }
.buddy-invite { @apply tw-mt-4 tw-border-t tw-border-panel-border tw-pt-4; }
.buddy-invite .field-label { overflow-wrap: anywhere; }
.buddy-select[aria-pressed="true"] { background: #174456; color: #c6f6f7; }
.buddy-placeholder { min-height: 215px; color: theme("colors.accent-cyan"); display: grid; align-content: center; gap: 7px; }
.ranking-table { width: 100%; table-layout: fixed; text-align: left; font-size: 14px; margin: 11px 0 0; }
.ranking-table th, .ranking-table td { padding: 9px 4px; border-bottom: 1px solid theme("colors.panel-border"); overflow-wrap: anywhere; }
.ranking-table th:first-child { width: 14%; }
.ranking-table th:nth-child(2) { width: 36%; }
.ranking-table th:not(:nth-child(2)), .ranking-table td { text-align: center; }
.ranking-table .mine { color: #a7ebf0; background: #15394c; }
@media (max-width: 760px) { .buddies-layout { grid-template-columns: minmax(0, 1fr); } }
</style>
