// 复制/合并到 Vue 2 项目 src/services/knowledge.js。
// api.js 使用本目录 vue2-api.js 的封装，令牌由真实登录获得。
import { request } from './api'

/** 读取课程名称等信息，用于动态显示星图的课程标题。 */
export function getCourse(courseId) {
  return request(`/courses/${encodeURIComponent(courseId)}`)
}

/** 读取同一响应内配套的 nodes/edges，直接传入星图组件。 */
export function getKnowledge(courseId) {
  return request(`/knowledge?courseId=${encodeURIComponent(courseId)}`)
}
