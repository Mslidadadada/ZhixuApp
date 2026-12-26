// Adapted from PanJiaChen/vue-element-admin 4.4.0 src/permission.js (MIT).
import { ApiError, getToken, handleUnauthorized } from './api'
import { loginLocation, router } from './router'
import { clearSession, restoreSession, signInNotice } from './session'

const whiteList = ['/login', '/session-unavailable']
const expiredMessage = '管理员会话已失效，请重新登录。'

router.beforeEach(async (to, _from, next) => {
  if (to.name === 'session-unavailable') {
    next()
    return
  }
  const hasToken = getToken()
  if (hasToken) {
    try {
      if (await restoreSession()) {
        next(to.path === '/login' ? { name: 'dashboard', replace: true } : undefined)
        return
      }
    } catch (error) {
      if (getToken() === hasToken) {
        if (!(error instanceof ApiError) || error.status !== 401) {
          next({ name: 'session-unavailable', query: { redirect: to.fullPath }, replace: true })
          return
        }
        clearSession()
        signInNotice.message = expiredMessage
      }
    }
  }

  next(whiteList.includes(to.path) ? undefined : loginLocation(to))
})

router.afterEach((to) => {
  document.title = to.meta?.title ? `${to.meta.title} | 知序管理后台` : '知序管理后台'
})

handleUnauthorized(() => {
  clearSession()
  signInNotice.message = expiredMessage
  if (router.currentRoute.name !== 'login') void router.replace(loginLocation(router.currentRoute))
})
