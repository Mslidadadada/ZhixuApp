// 复制到 Vue 项目的 src/services/api.js。
// 在 Vue 项目 .env.local 中配置 VITE_API_BASE_URL=http://127.0.0.1:8000/api/v1。
// 此模块提供调用方法；还需要把各页原来的 localStorage 读写替换为这些调用。
const BASE = (import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000/api/v1').replace(/\/$/, '')
const TOKEN_KEY = 'zhixu-api-token'

export function getToken() {
  return sessionStorage.getItem(TOKEN_KEY) || ''
}

export function clearToken() {
  sessionStorage.removeItem(TOKEN_KEY)
}

function query(values = {}) {
  const params = new URLSearchParams()
  Object.entries(values).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== '') params.set(key, String(value))
  })
  return params.size ? '?' + params.toString() : ''
}

export async function request(path, { method = 'GET', body, signal, blob = false } = {}) {
  const headers = {}
  const token = getToken()
  if (token) headers.Authorization = 'Bearer ' + token
  const multipart = body instanceof FormData
  if (body !== undefined && !multipart) headers['Content-Type'] = 'application/json'
  const response = await fetch(BASE + path, {
    method, headers, signal, body: body === undefined ? undefined : multipart ? body : JSON.stringify(body)
  })
  if (!response.ok) {
    const data = await response.json().catch(() => ({}))
    if (response.status === 401) clearToken()
    const error = new Error(data.error?.message || '请求失败，请稍后重试')
    error.status = response.status
    error.details = data.error?.details || []
    error.requestId = data.requestId || response.headers.get('X-Request-ID')
    throw error
  }
  if (response.status === 204) return null
  return blob ? response.blob() : response.json()
}

async function authenticate(path, body) {
  const result = await request(path, { method: 'POST', ...(body ? { body } : {}) })
  sessionStorage.setItem(TOKEN_KEY, result.accessToken)
  return result
}

const id = encodeURIComponent
export const api = {
  health: () => request('/health'),
  sendEmailCode: email => request('/auth/email-code', { method: 'POST', body: { email } }),
  register: body => authenticate('/auth/register', body),
  login: body => authenticate('/auth/login', body),
  demo: () => authenticate('/auth/demo'),
  logout: async () => { try { await request('/auth/logout', { method: 'POST' }) } finally { clearToken() } },
  me: () => request('/auth/me'),
  profile: () => request('/profile'),
  saveProfile: body => request('/profile', { method: 'PATCH', body }),
  courses: values => request('/courses' + query(values)),
  course: courseId => request('/courses/' + id(courseId)),
  createCourse: body => request('/courses', { method: 'POST', body }),
  updateCourse: (courseId, body) => request('/courses/' + id(courseId), { method: 'PATCH', body }),
  deleteCourse: courseId => request('/courses/' + id(courseId), { method: 'DELETE' }),
  materials: values => request('/materials' + query(values)),
  material: materialId => request('/materials/' + id(materialId)),
  uploadMaterial: (courseId, file) => {
    const body = new FormData()
    body.append('file', file)
    return request('/courses/' + id(courseId) + '/materials', { method: 'POST', body })
  },
  materialBlob: (materialId, inline = false) => request('/materials/' + id(materialId) + '/file' + query({ inline }), { blob: true }),
  deleteMaterial: materialId => request('/materials/' + id(materialId), { method: 'DELETE' }),
  questions: values => request('/questions' + query(values)),
  createQuestion: (courseId, body) => request('/courses/' + id(courseId) + '/questions', { method: 'POST', body }),
  submitAttempt: body => request('/attempts', { method: 'POST', body }),
  attempts: values => request('/attempts' + query(values)),
  mistakes: values => request('/mistakes' + query(values)),
  addMistakeToPlan: questionId => request('/mistakes/' + id(questionId) + '/plan', { method: 'POST' }),
  tasks: values => request('/tasks' + query(values)),
  createTask: body => request('/tasks', { method: 'POST', body }),
  updateTask: (taskId, body) => request('/tasks/' + id(taskId), { method: 'PATCH', body }),
  deleteTask: taskId => request('/tasks/' + id(taskId), { method: 'DELETE' }),
  report: values => request('/reports/summary' + query(values)),
  overview: () => request('/overview'),
  knowledge: courseId => request('/knowledge' + query({ courseId })),
  createNode: (courseId, body) => request('/courses/' + id(courseId) + '/knowledge/nodes', { method: 'POST', body }),
  createEdge: (courseId, body) => request('/courses/' + id(courseId) + '/knowledge/edges', { method: 'POST', body }),
  ask: (body, signal) => request('/assistant/ask', { method: 'POST', body, signal }),
  chatHistory: values => request('/assistant/history' + query(values)),
  exportData: () => request('/data/export', { blob: true }),
  resetData: (seedDemo = false) => request('/data/reset', { method: 'POST', body: { confirm: 'RESET_MY_LEARNING_DATA', seedDemo } })
}
