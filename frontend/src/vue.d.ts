import "vue/types/vue";

declare module "vue/types/vue" {
  interface Vue {
    readonly _uid: number;
    readonly _isDestroyed: boolean;
    readonly _isBeingDestroyed: boolean;
  }
}
