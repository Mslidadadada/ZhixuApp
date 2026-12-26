<template>
  <div class="modal-backdrop" @click.self="$emit('close')" @keydown.esc.prevent="$emit('close')">
    <section ref="dialog" class="app-modal panel" role="dialog" aria-modal="true" :aria-label="title" tabindex="-1"
      @keydown.tab="trap">
      <header>
        <h2>{{ title }}</h2>
        <button class="icon-button" aria-label="关闭弹窗" @click="$emit('close')">
          <AppIcon name="close" />
        </button>
      </header>
      <slot />
    </section>
  </div>
</template>
<script lang="ts">
import { createComponentRuntime } from "../utils/componentRuntime";
import { defineComponent } from "vue";
const runtime = createComponentRuntime<{
  previous: HTMLElement;
  previousOverflow: string;
}>();

const refs = (component: { $refs: unknown }) => component.$refs as {
  dialog: HTMLElement;
};

export default defineComponent({
  name: 'AppModal',
  props: { title: { type: String, required: true } },
  mounted() {
    runtime(this).previous = document.activeElement as HTMLElement
    runtime(this).previousOverflow = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    this.$nextTick(() => {
      const first = refs(this).dialog.querySelector<HTMLElement>('input, button, select, textarea, a[href]')
        ; (first || refs(this).dialog).focus()
    })
  },
  beforeDestroy() {
    document.body.style.overflow = runtime(this).previousOverflow
    if (runtime(this).previous && runtime(this).previous.isConnected) runtime(this).previous.focus()
  },
  methods: {
    trap(e) {
      const list = Array.from(
        refs(this).dialog.querySelectorAll<HTMLElement>(
          'button:not(:disabled), input:not(:disabled), select:not(:disabled), textarea:not(:disabled), a[href], [tabindex="0"]'
        )
      )
      const first = list[0]
      const last = list[list.length - 1]
      if (!first) {
        e.preventDefault()
        return
      }
      if (
        e.shiftKey &&
        (document.activeElement === first || document.activeElement === refs(this).dialog)
      ) {
        e.preventDefault()
        last.focus()
      } else if (!e.shiftKey && document.activeElement === last) {
        e.preventDefault()
        first.focus()
      }
    }
  }
})
</script>

<style scoped>
/* 本组件的布局、状态、动效与响应式样式。 */
.modal-backdrop {
  @apply tw-fixed;
  inset: 0;
  background: #010913c9;
  backdrop-filter: blur(7px);
  z-index: 90;
  @apply tw-flex tw-items-center tw-justify-center;
  padding: 20px;
}
.app-modal {
  width: 560px;
  @apply tw-max-w-full;
  max-height: 90dvh;
  @apply tw-overflow-y-auto;
  padding: 26px;
  box-shadow: 0 20px 100px #0009;
}
.app-modal > header {
  @apply tw-flex tw-justify-between tw-items-center;
}
.app-modal > header h2 {
  margin: 0;
}
@media (max-width: 767px) {
  .app-modal {
    padding: 20px;
    max-height: 86dvh;
  }
  .modal-backdrop {
    padding: 14px;
  }
}
</style>
