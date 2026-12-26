export interface AdminProfile {
  id: string
  username: string
  displayName: string
}

interface LoginResponse {
  accessToken: string
  expiresAt: string
  admin: AdminProfile
}

export interface Overview {
  users: number
  registeredUsers: number
  guestUsers: number
  courses: number
  activeCourses: number
  archivedCourses: number
  materials: number
  questions: number
}

export interface UserRow {
  id: string
  name: string
  email: string
  isGuest: boolean
  emailVerified: boolean
  createdAt: string
}

export interface CourseRow {
  id: string
  name: string
  teacher: string
  ownerId: string
  ownerName: string
  archived: boolean
  createdAt: string
}

export interface AuditRow {
  id: string
  adminName: string
  action: 'course.archive' | 'course.restore'
  ownerId: string
  courseId: string
  courseName: string
  createdAt: string
}

export interface Page<Row> {
  items: Row[]
  total: number
}

type PageQuery = {
  limit: number
  offset: number
}

export type UserKind = 'all' | 'registered' | 'guest'
export type CourseStatus = 'all' | 'active' | 'archived'

export class ApiError extends Error {
  constructor(readonly status: number, message: string) {
    super(message)
  }
}

export function errorMessage(error: unknown): string {
  return error instanceof ApiError ? error.message : '无法连接服务器，请稍后重试。'
}

const tokenKey = 'zhixu.admin.accessToken'

export function getToken(): string | null {
  return sessionStorage.getItem(tokenKey)
}

export function setToken(token: string | null): void {
  if (token) {
    sessionStorage.setItem(tokenKey, token)
  } else {
    sessionStorage.removeItem(tokenKey)
  }
}

let onUnauthorized = () => {}

export function handleUnauthorized(handler: () => void): void {
  onUnauthorized = handler
}

async function request<T>(
  path: string,
  options: { method?: 'POST' | 'PATCH'; body?: object; authenticated?: boolean; validateSession?: boolean } = {},
): Promise<T> {
  const token = options.authenticated === false ? null : getToken()
  const headers = new Headers({ Accept: 'application/json' })
  if (options.body) headers.set('Content-Type', 'application/json')
  if (token) headers.set('Authorization', `Bearer ${token}`)

  const response = await fetch(`/api/v1/admin${path}`, {
    method: options.method || 'GET',
    body: options.body ? JSON.stringify(options.body) : undefined,
    headers,
  })

  if (!response.ok) {
    const payload = await response.json().catch(() => null)
    const message = typeof payload?.error?.message === 'string' ? payload.error.message : '请求失败，请稍后重试。'
    if (response.status === 401 && token && token === getToken() && !options.validateSession) {
      setToken(null)
      onUnauthorized()
    }
    throw new ApiError(response.status, message)
  }

  if (response.status === 204) return undefined as T
  return (await response.json()) as T
}

function listPath(path: string, query: PageQuery & Record<string, string | number>): string {
  const params = new URLSearchParams()
  for (const [key, value] of Object.entries(query)) params.set(key, String(value))
  return `${path}?${params}`
}

export const adminApi = {
  login(username: string, password: string) {
    return request<LoginResponse>('/auth/login', { method: 'POST', body: { username, password }, authenticated: false })
  },
  me() {
    return request<AdminProfile>('/auth/me', { validateSession: true })
  },
  logout() {
    return request<void>('/auth/logout', { method: 'POST' })
  },
  overview() {
    return request<Overview>('/overview')
  },
  users(query: PageQuery & { q: string; kind: UserKind }) {
    return request<Page<UserRow>>(listPath('/users', query))
  },
  courses(query: PageQuery & { q: string; status: CourseStatus }) {
    return request<Page<CourseRow>>(listPath('/courses', query))
  },
  setCourseArchived(course: CourseRow, archived: boolean) {
    const owner = encodeURIComponent(course.ownerId)
    const id = encodeURIComponent(course.id)
    return request<CourseRow>(`/courses/${owner}/${id}`, { method: 'PATCH', body: { archived } })
  },
  audit(query: PageQuery) {
    return request<Page<AuditRow>>(listPath('/audit', { ...query }))
  },
}
