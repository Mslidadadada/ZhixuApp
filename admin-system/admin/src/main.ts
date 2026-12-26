import Vue from 'vue'
import Button from 'element-ui/lib/button'
import Input from 'element-ui/lib/input'
import Menu from 'element-ui/lib/menu'
import MenuItem from 'element-ui/lib/menu-item'
import 'element-ui/lib/theme-chalk/base.css'
import 'element-ui/lib/theme-chalk/button.css'
import 'element-ui/lib/theme-chalk/input.css'
import 'element-ui/lib/theme-chalk/menu.css'
import 'element-ui/lib/theme-chalk/menu-item.css'
import 'element-ui/lib/theme-chalk/message-box.css'
import { router } from './router'
import './permission'
import './styles.css'

Vue.use(Button)
Vue.use(Input)
Vue.use(Menu)
Vue.use(MenuItem)
Vue.config.productionTip = false

new Vue({
  router,
  render: (createElement) => createElement('router-view'),
}).$mount('#app')
