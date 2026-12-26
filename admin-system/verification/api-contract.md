# 管理接口约定

所有路径以 /api/v1/admin 为前缀。登录外的请求使用 Authorization: Bearer <admin-token>。普通用户令牌无管理权限。HTTP 错误与知序 API 共用 error.message 响应结构。列表统一按 limit（默认 20，上限 100）和 offset 分页。

| 方法 | 路径 | 输入与响应 |
|---|---|---|
| POST | /auth/login | {username,password} → {accessToken,expiresAt,admin:{id,username,displayName}} |
| GET | /auth/me | {id,username,displayName} |
| POST | /auth/logout | 204 |
| GET | /overview | {users,registeredUsers,guestUsers,courses,activeCourses,archivedCourses,materials,questions} |
| GET | /users | q, kind=all/registered/guest, limit, offset → {items,total} |
| GET | /courses | q, status=all/active/archived, limit, offset → {items,total} |
| PATCH | /courses/{owner_id}/{course_id} | {archived:boolean} → 更新后的课程行 |
| GET | /audit | limit, offset → {items,total} |

用户行 {id,name,email,isGuest,emailVerified,createdAt}，体验账号 email=""。课程行 {id,name,teacher,ownerId,ownerName,archived,createdAt}。审计行 {id,adminName,action,ownerId,courseId,courseName,createdAt}，action 为 course.archive 或 course.restore。审计不返回认证信息。客户端日期统一显示本地时间。记录为空时返回空列表和零计数。

