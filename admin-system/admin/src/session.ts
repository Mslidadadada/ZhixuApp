import { reactive } from 'vue'
import { adminApi, getToken, setToken, type AdminProfile } from './api'

export const session = reactive<{ admin: AdminProfile | null }>({ admin: null })
export const signInNotice = reactive({ message: '' })

export async function signIn(username: string, password: string): Promise<void> {
  const result = await adminApi.login(username.trim(), password)
  setToken(result.accessToken)
  session.admin = result.admin
  signInNotice.message = ''
}

export function clearSession(): void {
  setToken(null)
  session.admin = null
}

export async function restoreSession(): Promise<boolean> {
  const token = getToken()
  if (!token) return false
  if (session.admin) return true

  const admin = await adminApi.me()
  if (getToken() !== token) return false
  session.admin = admin
  return true
}

export async function signOut(): Promise<void> {
  await adminApi.logout()
  clearSession()
}
