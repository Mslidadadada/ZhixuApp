/** Vue 组件的非响应式资源，例如定时器、观察器和动画实例。 */
export function createComponentRuntime<T extends object>() {
  const instances = new WeakMap<object, Partial<T>>();
  return (component: object): Partial<T> => {
    let runtime = instances.get(component);
    if (!runtime) {
      runtime = {};
      instances.set(component, runtime);
    }
    return runtime;
  };
}
