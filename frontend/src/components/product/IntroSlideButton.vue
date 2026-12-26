<template>
  <div class="intro-slide" @touchstart.stop @touchend.stop>
    <div ref="track" class="intro-slide-track" :class="{ 'is-dragging': dragging }"
      :data-progress="Math.round(progress * 100)">
      <div class="intro-slide-fill" :style="{ width: `${progress * 100}%` }" aria-hidden="true" />
      <span class="intro-slide-label" :style="{ opacity: 1 - progress }">向右滑动，进入知序</span>
      <span class="intro-slide-destination" aria-hidden="true">»</span>
      <button ref="thumb" class="intro-slide-thumb" type="button" aria-label="进入知序"
        :style="{ transform: `translateX(${offset}px)` }" @pointerdown="start" @pointermove="move" @pointerup="end"
        @pointercancel="cancel" @lostpointercapture="cancel" @click="click">
        <AppIcon name="arrow" :size="22" />
      </button>
    </div>
    <span class="intro-slide-hint">拖动箭头或者滚动，进入产品首页</span>
  </div>
</template>
<script lang="ts">
import { createComponentRuntime } from "../../utils/componentRuntime";
import { defineComponent } from "vue";
import { gsap } from "gsap";
import { motionAllowed } from "../../utils/motion";
const runtime = createComponentRuntime<{
  snap: gsap.core.Tween;
  start: number;
  pointer: number;
  moved: boolean;
  suppressClick: boolean;
}>();

const refs = (component: { $refs: unknown }) => component.$refs as {
  thumb?: HTMLButtonElement;
  track: HTMLElement;
};

export default defineComponent({
  name: "IntroSlideButton",
  data: () => ({ offset: 0, travel: 1, dragging: false, completed: false }),
  computed: {
    progress() {
      return Math.min(1, this.offset / this.travel);
    },
  },
  mounted() {
    this.measure();
    window.addEventListener("resize", this.cancel);
  },
  beforeDestroy() {
    this.dragging = false;
    this.release();
    runtime(this).snap?.kill();
    window.removeEventListener("resize", this.cancel);
  },
  methods: {
    focus() {
      refs(this).thumb?.focus({ preventScroll: true });
    },
    measure() {
      this.travel = Math.max(
        1,
        refs(this).track.clientWidth - refs(this).thumb.offsetWidth - 12,
      );
    },
    start(e) {
      if (e.button !== 0 || !e.isPrimary || this.completed) return;
      runtime(this).snap?.kill();
      this.measure();
      runtime(this).start = e.clientX - this.offset;
      runtime(this).pointer = e.pointerId;
      runtime(this).moved = false;
      runtime(this).suppressClick = false;
      this.dragging = true;
      e.currentTarget.setPointerCapture(e.pointerId);
    },
    move(e) {
      if (!this.dragging || e.pointerId !== runtime(this).pointer) return;
      const distance = e.clientX - runtime(this).start;
      if (Math.abs(distance - this.offset) > 4 || distance > 5)
        runtime(this).moved = true;
      this.offset = Math.max(0, Math.min(this.travel, distance));
    },
    end(e) {
      if (!this.dragging || e.pointerId !== runtime(this).pointer) return;
      this.dragging = false;
      runtime(this).suppressClick = runtime(this).moved;
      this.release();
      if (runtime(this).moved && this.progress >= 0.82) this.complete();
      else this.snapBack();
    },
    release() {
      if (
        runtime(this).pointer != null &&
        refs(this).thumb?.hasPointerCapture(runtime(this).pointer)
      )
        refs(this).thumb.releasePointerCapture(runtime(this).pointer);
      runtime(this).pointer = null;
    },
    cancel() {
      if (!this.dragging) return;
      this.dragging = false;
      runtime(this).suppressClick = true;
      this.release();
      this.snapBack();
    },
    snapBack() {
      runtime(this).snap?.kill();
      runtime(this).snap = gsap.to(this, {
        offset: 0,
        duration: motionAllowed() ? 0.28 : 0,
        ease: "power3.out",
      });
    },
    click(e) {
      // Pointer Events 后浏览器仍可能派发 click；短拖动不能误触进入。键盘 click 的 detail 为 0。
      if (runtime(this).suppressClick && e.detail !== 0) {
        runtime(this).suppressClick = false;
        return;
      }
      this.complete();
    },
    complete() {
      if (this.completed) return;
      this.completed = true;
      runtime(this).snap?.kill();
      this.offset = this.travel;
      this.$emit("complete");
    },
  },
});
</script>
<style scoped>
.intro-slide {
  width: min(286px, calc(100vw - 48px));
  @apply tw-text-center;
}
.intro-slide-track {
  @apply tw-relative;
  height: 58px;
  border: 1px solid #316f88;
  @apply tw-rounded-[40px];
  background: #0a2b40;
  @apply tw-overflow-hidden;
  @apply tw-select-none;
}
.intro-slide-label {
  @apply tw-absolute;
  inset: 0 25px 0 48px;
  @apply tw-grid tw-place-items-center;
  font-size: 12px;
  letter-spacing: 1px;
  color: #b7d6e5;
  @apply tw-pointer-events-none;
}
.intro-slide-fill {
  @apply tw-absolute;
  inset: 0 auto 0 0;
  background: linear-gradient(90deg, #1e6575, #3594a6);
  @apply tw-pointer-events-none;
}
.intro-slide-destination {
  @apply tw-absolute;
  right: 16px;
  top: 15px;
  font-size: 20px;
  color: #5c9aaf;
}
.intro-slide-thumb {
  @apply tw-absolute;
  top: 6px;
  left: 6px;
  width: 44px;
  height: 44px;
  @apply tw-grid tw-place-items-center;
  border-radius: 50%;
  background: #75deee;
  color: #052b3b;
  @apply tw-cursor-grab;
  touch-action: none;
  box-shadow: 0 0 22px #5ed5e526;
}
.intro-slide-thumb:focus-visible {
  outline: 2px solid #e5faff;
  outline-offset: -4px;
}
.is-dragging .intro-slide-thumb {
  @apply tw-cursor-grabbing;
}
.intro-slide-hint {
  @apply tw-block;
  margin-top: 10px;
  color: #759db5;
  font-size: 9px;
  letter-spacing: 0.5px;
}
@media (max-height: 560px) and (min-width: 600px) {
  .intro-slide-track {
    height: 52px;
  }
  .intro-slide-thumb {
    width: 38px;
    height: 38px;
  }
  .intro-slide-hint {
    font-size: 8px;
  }
}
</style>
