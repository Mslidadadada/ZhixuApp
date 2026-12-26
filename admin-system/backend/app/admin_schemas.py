"""面向后台界面的公开请求与响应结构。"""
from typing import Generic, Literal, TypeVar

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, SecretStr, StrictBool


class AdminLoginInput(BaseModel):
    model_config = ConfigDict(extra='forbid')
    username: str = Field(min_length=1, max_length=64, description='由部署人员创建的管理用户名。')
    password: SecretStr = Field(min_length=1, max_length=128, description='管理账号密码。')


class AdminArchiveInput(BaseModel):
    model_config = ConfigDict(extra='forbid')
    archived: StrictBool = Field(description='true 归档课程，false 恢复课程。')


class AdminIdentityOut(BaseModel):
    id: str = Field(description='管理账号 ID。')
    username: str = Field(description='管理用户名。')
    displayName: str = Field(description='管理员显示名称。')


class AdminLoginOut(BaseModel):
    accessToken: str = Field(description='独立管理会话的 Bearer 令牌。')
    expiresAt: AwareDatetime = Field(description='管理会话到期时间，UTC。')
    admin: AdminIdentityOut = Field(description='当前管理员身份。')


class AdminOverviewOut(BaseModel):
    users: int = Field(ge=0, description='学习账号总数。')
    registeredUsers: int = Field(ge=0, description='正式学习账号数。')
    guestUsers: int = Field(ge=0, description='体验账号数。')
    courses: int = Field(ge=0, description='课程总数。')
    activeCourses: int = Field(ge=0, description='未归档课程数。')
    archivedCourses: int = Field(ge=0, description='已归档课程数。')
    materials: int = Field(ge=0, description='资料总数。')
    questions: int = Field(ge=0, description='当前题库题目总数。')


class AdminUserOut(BaseModel):
    id: str = Field(description='学习账号 ID。')
    name: str = Field(description='学习账号显示名称。')
    email: str = Field(description='正式账号的登录邮箱。体验账号为空字符串。')
    isGuest: bool = Field(description='是否为体验账号。')
    emailVerified: bool = Field(description='登录邮箱是否已验证。')
    createdAt: AwareDatetime = Field(description='账号创建时间，UTC。')


class AdminCourseOut(BaseModel):
    id: str = Field(description='课程 ID，与 ownerId 组合唯一。')
    name: str = Field(description='课程名称。')
    teacher: str = Field(description='课程教师。')
    ownerId: str = Field(description='所属学习账号 ID。')
    ownerName: str = Field(description='所属学习账号显示名称。')
    archived: bool = Field(description='课程是否已归档。')
    createdAt: AwareDatetime = Field(description='课程创建时间，UTC。')


class AdminAuditOut(BaseModel):
    id: str = Field(description='审计记录 ID。')
    adminName: str = Field(description='执行操作时的管理员显示名称。')
    action: Literal['course.archive', 'course.restore'] = Field(description='课程归档或恢复操作。')
    ownerId: str = Field(description='操作时的课程所属学习账号 ID。')
    courseId: str = Field(description='操作时的课程 ID。')
    courseName: str = Field(description='操作时的课程名称。')
    createdAt: AwareDatetime = Field(description='操作时间，UTC。')


RowType = TypeVar('RowType')


class AdminPage(BaseModel, Generic[RowType]):
    items: list[RowType] = Field(description='本页记录。')
    total: int = Field(ge=0, description='符合筛选条件的记录总数。')
