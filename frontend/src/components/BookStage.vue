<template>
  <div class="book-stage" :class="['stage-' + state, { compact }]" aria-hidden="true">
    <img class="stage-book" :src="asset('book')" alt="" /><img v-for="layer in layers" :key="layer" class="stage-layer"
      :class="'layer-' + layer" :src="asset(layer)" alt="" />
  </div>
</template>

<script lang="ts">
import { defineComponent } from "vue";
import { asset } from '../utils/assets'
export default defineComponent({
  name: 'BookStage',
  props: { state: { type: String, default: 'idle' }, compact: Boolean },
  computed: {
    layers() {
      // 不同的显示方式
      return [
        this.state === 'email'
          ? 'email'
          : this.state === 'password'
            ? 'locked'
            : this.state === 'reveal'
              ? 'unlocked'
              : this.state === 'graph'
                ? 'graph'
                : this.state === 'ready'
                  ? 'ready'
                  : 'cards'
      ]
    }
  },
  methods: { asset }
})
</script>
<style scoped>
.book-stage {
  @apply tw-relative tw-w-full;
  aspect-ratio: 1.6;
  isolation: isolate;
  @apply tw-pointer-events-none;
}
.book-stage img {
  @apply tw-absolute;
  left: 0;
  top: 0;
  @apply tw-w-full tw-h-full tw-object-contain;
}
.book-stage .stage-book {
  width: 70%;
  height: 70%;
  left: 15%;
  top: 17%;
}
.book-stage .stage-layer {
  clip-path: inset(0 0 28%);
  animation: float-pages 6s ease-in-out infinite;
}
.book-stage .layer-email {
  opacity: 0.82;
}
.book-stage .layer-locked,
.book-stage .layer-unlocked {
  width: 70%;
  height: 70%;
  left: 15%;
  top: 10%;
  opacity: 0.72;
}
.book-stage .layer-graph {
  opacity: 0.7;
}
.book-stage.compact {
  max-height: 430px;
}
@keyframes float-pages {
  50% {
    transform: translateY(-8px);
  }
}
@media (prefers-reduced-motion: reduce) {
  .book-stage .stage-layer {
    animation: none;
  }
}
</style>
