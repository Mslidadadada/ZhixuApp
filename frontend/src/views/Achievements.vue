<template>
  <div>
    <header class="page-heading">
      <div>
        <h1>学习成就</h1>
        <p>回顾学习天数和任务进度，补上漏签的日子。</p>
      </div>
      <button v-if="wallet" type="button" class="button secondary" @click="scrollShop">积分商城</button>
    </header>
    <p v-if="loading && !stats" class="panel achievement-panel" role="status">正在读取学习成就…</p>
    <p v-if="error" class="error-message" role="alert">
      {{ error }} <button type="button" class="text-button" @click="load">重试</button>
    </p>
    <template v-if="stats">
      <p v-if="walletNotice" class="muted small" role="status">
        {{ walletNotice }} <button type="button" class="text-button" @click="load">重试</button>
      </p>
      <section class="panel achievement-panel">
        <div class="achievement-summary">
          <div class="primary-stat"><span>累计学习</span><strong>{{ stats.learningDays }}</strong><span>天</span></div>
          <div class="supporting-stat"><span>累计签到</span><strong>{{ stats.checkInDays }} 天</strong></div>
          <div class="supporting-stat"><span>已完成任务</span><strong>{{ stats.completedTasks }} 项</strong></div>
        </div>
        <div class="tw-flex tw-flex-wrap tw-items-baseline tw-justify-between tw-gap-x-4">
          <h2>{{ wallet ? "最近七天签到" : "最近七天" }}</h2>
          <p v-if="wallet" class="small muted tw-m-0">补签卡 {{ wallet.cards }} 张 · 仅补过去 6 天</p>
        </div>
        <ol class="activity-days">
          <li v-for="day in stats.recentDays" :key="day.day">
            <button v-if="wallet && day.canMakeUp" type="button" class="activity-slot available" :disabled="saving"
              :aria-label="'补签 ' + day.day + (day.active ? '，当天已学习' : '')" @click="chooseDay(day.day)">
              <time :datetime="day.day">{{ formatDay(day.day) }}</time>
              <span>
                补签 <span v-if="day.active" class="activity-dot" title="当天已学习" aria-label="当天已学习" />
              </span>
            </button>
            <div v-else class="activity-slot"
              :class="{ signed: day.checkIn || (!wallet && day.active), restored: day.checkIn === 'makeup' }">
              <time :datetime="day.day">{{ formatDay(day.day) }}</time>
              <span>{{ dayLabels[day.checkIn || ""] || (day.active ? "已学习" : wallet ? "待签到" : "未记录") }}</span>
            </div>
          </li>
        </ol>
      </section>

      <div class="tw-mt-4 tw-grid tw-gap-4" :class="{ 'xl:tw-grid-cols-[minmax(0,1fr)_minmax(250px,0.4fr)]': stats.badges?.length }">
        <section v-if="stats.badges?.length" class="panel achievement-panel" aria-labelledby="badge-wall">
          <div class="tw-flex tw-flex-wrap tw-items-baseline tw-justify-between tw-gap-x-3">
            <h2 id="badge-wall">徽章墙</h2>
            <span class="small muted">已解锁 {{ earnedBadges }} / {{ stats.badges.length }} 枚</span>
          </div>
          <ul class="badge-wall">
            <li v-for="badge in stats.badges" :key="badge.id" :class="{ earned: badge.earned }">
              <span class="badge-medal" :data-badge="badge.id">
                <AppIcon :name="badgeIcons[badge.id] || 'medal'" :size="23" />
              </span>
              <strong>{{ badge.name }}</strong>
              <small>{{ badge.description }}</small>
              <span v-if="badge.earned" class="badge-state"><AppIcon name="check" :size="12" /> 已解锁</span>
              <span v-else class="badge-state">{{ badge.progress }} / {{ badge.target }}</span>
            </li>
          </ul>
        </section>
        <section class="panel achievement-panel task-panel">
          <h2>任务完成情况</h2>
          <p class="task-total">{{ stats.completedTasks }} / {{ stats.completedTasks + stats.pendingTasks }} 项已完成</p>
          <progress class="task-progress" :value="stats.completedTasks" :max="Math.max(1, stats.completedTasks + stats.pendingTasks)"
            aria-label="任务完成进度" />
          <p class="muted small">还有 {{ stats.pendingTasks }} 项待完成。</p>
          <router-link to="/app/plan" class="text-button">查看复习计划</router-link>
        </section>
      </div>

      <section v-if="wallet" class="panel achievement-panel tw-mt-4" aria-labelledby="rewards-shop-heading">
        <header class="shop-heading">
          <div>
            <h2 id="rewards-shop-heading" ref="shopHeading" tabindex="-1">积分商城</h2>
            <p class="muted small tw-m-0">签到 +{{ wallet.signPoints }} 积分，首次完成任务 +{{ wallet.taskPoints }} 积分。</p>
            <p class="muted small tw-mb-0">每完成 {{ wallet.tasksPerCard }} 项新任务送一张补签卡，本轮进度 {{ wallet.tasksTowardCard }}/{{ wallet.tasksPerCard }}。</p>
          </div>
          <div class="shop-balance">
            <span>可用积分 <strong>{{ wallet.points }}</strong></span>
            <span>补签卡 <strong>{{ wallet.cards }} 张</strong></span>
          </div>
        </header>
        <p v-if="shopError" class="error-message" role="alert">{{ shopError }}</p>
        <p v-if="message" class="tw-text-cyan-200" role="status">{{ message }}</p>
        <ul class="shop-items">
          <li v-for="item in wallet.items" :key="item.id">
            <span v-if="item.kind === 'card'" class="shop-ticket"><AppIcon name="ticket" :size="24" /></span>
            <UserAvatar v-else :name="item.name" :frame="item.id" :src="avatar" :size="34" />
            <div>
              <strong>{{ item.name }}</strong>
              <p class="muted small tw-mb-0 tw-mt-1">{{ item.description }}</p>
            </div>
            <div class="shop-actions">
              <button v-if="item.kind === 'frame' && item.owned" class="button secondary" type="button"
                :disabled="saving" @click="wear(wallet.avatarFrame === item.id ? null : item.id)">
                {{ wallet.avatarFrame === item.id ? "卸下头像框" : "佩戴头像框" }}
              </button>
              <button v-else class="button secondary" type="button" :disabled="saving || wallet.points < item.price"
                @click="redeem(item)">{{ item.price }} 积分兑换</button>
            </div>
          </li>
        </ul>
      </section>
      <AppModal v-if="wallet && makeUpDay" title="补签" @close="closeMakeUp">
        <p v-if="wallet.cards">使用 1 张补签卡补签 {{ makeUpDay }}？补签会计入累计签到天数。</p>
        <p v-else>还没有补签卡。可以在积分商城兑换，或完成学习任务领取。</p>
        <p v-if="makeUpError" class="error-message" role="alert">{{ makeUpError }}</p>
        <div class="tw-flex tw-flex-wrap tw-justify-end tw-gap-2">
          <button type="button" class="button secondary" :disabled="saving" @click="closeMakeUp">返回</button>
          <button v-if="wallet.cards" type="button" class="button primary" :disabled="saving" @click="makeUp">确认补签</button>
          <button v-else type="button" class="button primary" @click="openShop">前往积分商城</button>
        </div>
      </AppModal>
    </template>
  </div>
</template>

<script lang="ts">
import { defineComponent } from "vue";
import AppModal from "../components/AppModal.vue";
import UserAvatar from "../components/UserAvatar.vue";
import { equipFrame, getAchievements, getWallet, learningEvents, makeUpCheckIn, redeemReward,
  type Achievements, type RewardItem, type Wallet } from "../services/learning";
import { notify, state } from "../store";
import type { AvatarFrame } from "../types/domain";

export default defineComponent({
  name: "Achievements",
  components: { AppModal, UserAvatar },
  data: () => ({
    stats: null as Achievements | null, wallet: null as Wallet | null, loading: true, error: "",
    active: true, revision: 0, saving: false, makeUpDay: "", makeUpError: "", shopError: "", walletNotice: "", message: "",
    dayLabels: { normal: "已签到", makeup: "已补签" } as Record<string, string>,
    redeemRequests: new Map<RewardItem["id"], string>(),
    badgeIcons: { first: "spark", early: "sun", practice: "edit", week: "calendar", tasks: "medal" } as Record<string, string>,
  }),
  computed: {
    earnedBadges() {
      return this.stats?.badges?.filter(badge => badge.earned).length ?? 0;
    },
    avatar() {
      return state.settings.avatar;
    },
  },
  created() {
    learningEvents.$on("check-in", this.load);
    learningEvents.$on("reset", this.load);
    void this.load();
  },
  beforeDestroy() {
    this.active = false;
    learningEvents.$off("check-in", this.load);
    learningEvents.$off("reset", this.load);
  },
  methods: {
    formatDay(day: string) {
      return day.slice(5).replace("-", "/");
    },
    async load() {
      const revision = ++this.revision;
      this.loading = true;
      this.error = "";
      try {
        const [stats, wallet] = await Promise.allSettled([getAchievements(), getWallet()]);
        if (!this.active || this.revision !== revision) return;
        if (stats.status === "rejected") throw stats.reason;
        this.stats = stats.value;
        if (wallet.status === "fulfilled") {
          this.updateWallet(wallet.value);
          this.walletNotice = "";
        } else {
          this.wallet = null;
          this.walletNotice = wallet.reason?.status === 404
            ? "当前后端版本尚未提供补签和积分商城。"
            : "暂时无法读取积分和补签卡，请稍后重试。";
        }
      } catch (error) {
        if (this.active && this.revision === revision && error.name !== "AbortError")
          this.error = error.message || "学习成就读取失败。";
      } finally {
        if (this.active && this.revision === revision) this.loading = false;
      }
    },
    updateWallet(wallet: Wallet) {
      this.wallet = wallet;
      state.settings.avatarFrame = wallet.avatarFrame;
      if (state.account) state.account.profile.avatarFrame = wallet.avatarFrame;
    },
    chooseDay(day: string) {
      this.makeUpError = "";
      this.makeUpDay = day;
    },
    closeMakeUp() {
      if (!this.saving) this.makeUpDay = "";
    },
    scrollShop() {
      const heading = this.$refs.shopHeading as HTMLElement | undefined;
      heading?.focus({ preventScroll: true });
      heading?.scrollIntoView({ block: "start" });
    },
    openShop() {
      this.closeMakeUp();
      this.$nextTick(this.scrollShop);
    },
    async makeUp() {
      if (!this.makeUpDay || this.saving) return;
      this.saving = true;
      this.makeUpError = "";
      try {
        const result = await makeUpCheckIn(this.makeUpDay);
        if (!this.active) return;
        this.updateWallet(result.wallet);
        this.makeUpDay = "";
        notify(result.created ? `已补签 ${result.day}` : `${result.day} 已补签`);
        await this.load();
      } catch (error) {
        if (this.active && error.name !== "AbortError") this.makeUpError = error.message || "补签失败，请重试。";
      } finally {
        if (this.active) this.saving = false;
      }
    },
    async shopAction(action: () => Promise<Wallet>, success: string) {
      if (this.saving) return;
      this.saving = true;
      this.shopError = "";
      this.message = "";
      try {
        const wallet = await action();
        if (!this.active) return;
        this.updateWallet(wallet);
        this.message = success;
      } catch (error) {
        if (this.active && error.name !== "AbortError") this.shopError = error.message || "商城操作失败，请重试。";
      } finally {
        if (this.active) this.saving = false;
      }
    },
    redeem(item: RewardItem) {
      return this.shopAction(async () => {
        const requestId = this.redeemRequests.get(item.id) ??
          Array.from(crypto.getRandomValues(new Uint8Array(12)), byte => byte.toString(16).padStart(2, "0")).join("");
        this.redeemRequests.set(item.id, requestId);
        const wallet = await redeemReward(item.id, requestId);
        this.redeemRequests.delete(item.id);
        return wallet;
      }, `已兑换${item.name}。`);
    },
    wear(frame: AvatarFrame | null) {
      return this.shopAction(() => equipFrame(frame), frame ? "头像框已佩戴。" : "头像框已卸下。");
    },
  },
});
</script>

<style scoped>
.achievement-panel { padding: clamp(16px, 3vw, 27px); min-width: 0; }
.achievement-panel h2 { font-size: 19px; margin: 0 0 13px; }
.achievement-summary { display: grid; grid-template-columns: 1.5fr 1fr 1fr; gap: 14px; padding-bottom: 19px;
  margin-bottom: 19px; border-bottom: 1px solid theme("colors.panel-border"); }
.primary-stat { color: #84e7ef; display: flex; flex-wrap: wrap; align-items: baseline; gap: 0 8px; }
.primary-stat strong { font-size: clamp(39px, 7vw, 64px); line-height: 1; font-variant-numeric: tabular-nums; }
.supporting-stat { border-left: 1px solid theme("colors.panel-border"); padding-left: 12px; display: grid; align-content: center; gap: 4px; }
.supporting-stat span { color: theme("colors.muted"); }
.supporting-stat strong { font-size: clamp(16px, 3vw, 22px); }
.activity-days { display: grid; grid-template-columns: repeat(7, minmax(0, 1fr)); gap: 6px; padding: 0; margin: 0; list-style: none; }
.activity-slot { @apply tw-grid tw-w-full tw-justify-items-center tw-gap-1 tw-rounded-md tw-border tw-border-panel-border;
  padding: 7px 0; min-height: 45px; color: theme("colors.muted"); font-size: 12px; font-variant-numeric: tabular-nums; }
.activity-slot.signed { color: #b5f8ef; background: #143b48; border-color: #2a7985; }
.activity-slot.restored { color: #ffe1a4; background: #352c21; border-color: #836c43; }
.activity-slot.available { border-style: dashed; background: transparent; cursor: pointer; }
.activity-slot.available:hover, .activity-slot.available:focus-visible { border-color: #84e7ef; color: #b5f8ef; }
.activity-dot { @apply tw-inline-block tw-h-1.5 tw-w-1.5 tw-rounded-full tw-bg-cyan-300 tw-align-middle; }
.task-total { color: theme("colors.ink"); font-size: 19px; }
.task-progress { display: block; width: 100%; height: 10px; accent-color: #46cbd7; margin: 12px 0; }
.badge-wall { @apply tw-m-0 tw-grid tw-list-none tw-p-0;
  grid-template-columns: repeat(auto-fit, minmax(min(128px, 100%), 1fr)); }
.badge-wall li { @apply tw-grid tw-content-start tw-justify-items-center tw-gap-2 tw-border-b tw-border-panel-border tw-px-2 tw-py-4 tw-text-center; }
.badge-wall small { @apply tw-text-muted; }
.badge-medal { @apply tw-grid tw-h-11 tw-w-11 tw-place-items-center tw-rounded-full tw-border; color: #a1bdd2; }
.earned .badge-medal { color: #b6f8ef; background: #143b48; border-color: #368692; box-shadow: 0 0 0 3px #143b484d; }
.earned .badge-medal[data-badge="early"], .earned .badge-medal[data-badge="tasks"] {
  color: #ffe1a4; background: #352c21; border-color: #836c43; box-shadow: 0 0 0 3px #43362688;
}
.badge-state { @apply tw-inline-flex tw-items-center tw-gap-1 tw-text-xs tw-text-muted; }
.earned .badge-state { color: #b6f8ef; }
.shop-heading { @apply tw-flex tw-flex-wrap tw-items-start tw-justify-between tw-gap-4 tw-border-b tw-border-panel-border tw-pb-4; }
#rewards-shop-heading { scroll-margin-top: 100px; }
.shop-balance { @apply tw-flex tw-flex-wrap tw-gap-x-4 tw-gap-y-1 tw-text-sm tw-text-muted; }
.shop-balance strong { @apply tw-ml-1 tw-text-base tw-text-amber-200; }
.shop-items { @apply tw-m-0 tw-list-none tw-p-0; }
.shop-items li { @apply tw-grid tw-items-center tw-gap-4 tw-border-b tw-border-panel-border tw-py-4; grid-template-columns: 40px 1fr auto; }
.shop-items li:last-child { @apply tw-border-0 tw-pb-0; }
.shop-items .shop-ticket { @apply tw-grid tw-h-9 tw-w-9 tw-place-items-center tw-rounded-md tw-text-amber-200; background: #352c21; }
@media (max-width: 630px) {
  .achievement-summary { grid-template-columns: 1fr 1fr; }
  .primary-stat { grid-column: 1 / -1; }
  .activity-days { gap: 3px; }
  .activity-slot { font-size: 10px; }
  .shop-items li { grid-template-columns: 36px minmax(0, 1fr); }
  .shop-actions { grid-column: 2; }
}
</style>
