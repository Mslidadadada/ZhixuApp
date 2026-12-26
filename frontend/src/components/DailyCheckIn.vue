<template>
  <div class="daily-check-in">
    <button class="button secondary check-in-trigger" type="button" :disabled="busy"
      :aria-busy="busy ? 'true' : 'false'" @click="sign">
      <AppIcon :name="today?.checkedIn ? 'check' : 'calendar'" :size="17" />
      <span>{{ today?.checkedIn ? "已签到" : "签到" }}</span>
    </button>
    <AppModal v-if="result" :title="result.created ? '签到成功' : '今日已签到'" @close="close">
      <div class="check-in-result">
        <div v-if="result.created && animate" class="confetti" aria-hidden="true">
          <i v-for="(piece, index) in confetti" :key="index" :style="piece" />
        </div>
        <span class="check-in-seal" aria-hidden="true"><AppIcon name="check" :size="32" /></span>
        <time :datetime="result.day">{{ result.day }} · 今日学习已记录</time>
        <p>{{ result.message }}</p>
        <strong v-if="result.pointsEarned" class="tw-text-amber-300">+{{ result.pointsEarned }} 积分</strong>
      </div>
      <div class="check-in-actions">
        <button class="button secondary" type="button" @click="close">继续学习</button>
        <router-link to="/app/achievements" class="button primary" @click.native="close">成就与补签</router-link>
      </div>
    </AppModal>
  </div>
</template>

<script lang="ts">
import { defineComponent } from "vue";
import AppModal from "./AppModal.vue";
import { checkIn, getCheckIn, learningEvents, type CheckIn } from "../services/learning";
import { motionAllowed } from "../utils/motion";
import { notify } from "../store";

const colors = ["#5ad5f4", "#ffca70", "#f391b9", "#9cf3c4"];
const confetti = Array.from({ length: 24 }, (_, index) => ({
  "--x": Math.round(Math.cos(index * 2.4) * (45 + index * 5)) + "px",
  "--y": Math.round(Math.sin(index * 2.4) * 60 - 36) + "px",
  "--turn": (index * 51) + "deg",
  "--delay": (index % 5) * 28 + "ms",
  background: colors[index % colors.length],
}));

export default defineComponent({
  name: "DailyCheckIn",
  components: { AppModal },
  data: () => ({
    today: null as CheckIn | null,
    result: null as CheckIn | null,
    busy: false,
    active: true,
    refreshTimer: 0,
    revision: 0,
    confetti,
  }),
  computed: { animate: motionAllowed },
  mounted() {
    void this.refresh();
    document.addEventListener("visibilitychange", this.refresh);
    this.refreshTimer = window.setInterval(this.refresh, 60000);
    learningEvents.$on("reset", this.refresh);
  },
  beforeDestroy() {
    this.active = false;
    window.clearInterval(this.refreshTimer);
    document.removeEventListener("visibilitychange", this.refresh);
    learningEvents.$off("reset", this.refresh);
  },
  methods: {
    async refresh() {
      if (document.hidden || this.busy) return;
      const revision = ++this.revision;
      try {
        const result = await getCheckIn();
        if (this.active && revision === this.revision) this.today = result;
      } catch {
        // 点击签到时会重试并显示请求错误。
      }
    },
    async sign() {
      if (this.busy) return;
      this.busy = true;
      this.revision++;
      try {
        const result = await checkIn();
        if (!this.active) return;
        this.today = result;
        this.result = result;
        if (result.created) {
          this.$emit("encourage", result.message);
          learningEvents.$emit("check-in");
        }
      } catch (error) {
        if (this.active && error.name !== "AbortError") notify(error.message || "签到失败，请重试。");
      } finally {
        if (this.active) this.busy = false;
      }
    },
    close() {
      if (this.result?.created) this.$emit("celebration-ended");
      this.result = null;
    },
  },
});
</script>

<style scoped>
.daily-check-in { flex: none; }
.check-in-trigger { min-height: 36px; padding: 5px 11px; white-space: nowrap; font-size: 13px; }
.check-in-result { position: relative; display: grid; justify-items: center; gap: 10px; padding: 18px 0 20px; text-align: center; overflow: hidden; }
.check-in-seal { display: grid; place-items: center; width: 66px; height: 66px; border-radius: 50%; color: #75e5ef; border: 1px solid #2c9ba9; background: #123c51; }
.check-in-result time { color: theme("colors.muted"); font-size: 13px; }
.check-in-result p { color: theme("colors.ink"); font-size: 17px; max-width: 26ch; margin: 0; }
.check-in-actions { display: flex; flex-wrap: wrap; justify-content: center; gap: 8px; }
.confetti { position: absolute; top: 52px; left: 50%; pointer-events: none; }
.confetti i { position: absolute; width: 6px; height: 10px; border-radius: 2px; opacity: 0;
  animation: confetti-flight 1.35s ease-out var(--delay) both; }
@keyframes confetti-flight {
  14% { opacity: 1; }
  55% { opacity: 1; transform: translate(var(--x), var(--y)) rotate(var(--turn)); }
  100% { opacity: 0; transform: translate(var(--x), calc(var(--y) + 88px)) rotate(calc(var(--turn) + 110deg)); }
}
@media (max-width: 480px) {
  .check-in-trigger { padding: 4px 6px; font-size: 12px; gap: 3px; }
}
</style>
