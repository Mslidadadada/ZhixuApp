import Vue from 'vue'
import VueRouter, { type Route, type RouteConfig } from 'vue-router'
import Layout from './layout/index.vue'
import LoginPage from './views/LoginPage.vue'
import SessionUnavailable from './views/SessionUnavailable.vue'

Vue.use(VueRouter)

export const adminRoutes = [
  { path: '/dashboard', name: 'dashboard', title: '总览', icon: 'el-icon-data-board', component: () => import('./views/DashboardPage.vue') },
  { path: '/users', name: 'users', title: '用户管理', icon: 'el-icon-user', component: () => import('./views/UsersPage.vue') },
  { path: '/courses', name: 'courses', title: '课程管理', icon: 'el-icon-notebook-1', component: () => import('./views/CoursesPage.vue') },
  { path: '/audit', name: 'audit', title: '操作日志', icon: 'el-icon-tickets', component: () => import('./views/AuditPage.vue') },
] as const

const children: RouteConfig[] = adminRoutes.map(({ path, name, title, component }) => ({
  path,
  name,
  component,
  meta: { title },
}))

export const router = new VueRouter({
  mode: 'hash',
  routes: [
    { path: '/login', name: 'login', component: LoginPage, meta: { title: '管理员登录' } },
    { path: '/session-unavailable', name: 'session-unavailable', component: SessionUnavailable, meta: { title: '连接暂不可用' } },
    { path: '/', component: Layout, redirect: { name: 'dashboard' }, children },
    { path: '*', redirect: { name: 'dashboard' } },
  ],
  scrollBehavior: () => ({ x: 0, y: 0 }),
})

export function loginLocation(route: Route) {
  return { name: 'login', query: { redirect: route.fullPath }, replace: true }
}

export function loginDestination(redirect: Route['query'][string]): string {
  if (typeof redirect !== 'string' || !redirect.startsWith('/') || redirect.startsWith('//')) return '/dashboard'
  const route = router.match(redirect)
  return adminRoutes.some(({ name }) => name === route.name) && !route.redirectedFrom ? route.fullPath : '/dashboard'
}
