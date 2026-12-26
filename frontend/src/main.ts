import Vue, { type VueConstructor } from 'vue'
import App from './App.vue'
import router from './router'
import Icon from './components/AppIcon.vue'
import AnimatedNumber from './components/AnimatedNumber.vue'
import { pageReveal } from './utils/motion'
import './styles/main.css'

Vue.config.productionTip = false
Vue.component('AnimatedNumber', AnimatedNumber as unknown as VueConstructor)
Vue.component('AppIcon', Icon)
Vue.directive('page-reveal', pageReveal)
new Vue({ router, render: (h) => h(App) }).$mount('#app')
