"""知序后台的认证、业务查询和课程审核。"""
from datetime import timedelta
import re
import secrets
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Request, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import delete, func, select
from sqlalchemy.orm import contains_eager

from . import admin_schemas as schema
from .admin_accounts import normalize_admin_username
from .dependencies import DB, paginated, rate
from .models import AdminAccount, AdminAuditLog, AdminSession, Course, Material, Question, User, utcnow
from .parameters import CourseStatus
from .responses import ERROR_RESPONSES
from .security import check_password, token_digest
from .serializers import iso


router = APIRouter(
    prefix='/admin', tags=['知序管理后台'],
    responses={code: ERROR_RESPONSES[code] for code in (401, 413, 422, 503)},
)
admin_bearer = HTTPBearer(
    auto_error=False, scheme_name='AdminBearer',
    description='使用管理后台登录返回的 accessToken，提交 Authorization: Bearer <令牌>。',
)
PageLimit = Annotated[int, Query(ge=1, le=100, description='每页记录数，默认 20，最多 100。')]
PageOffset = Annotated[int, Query(ge=0, le=2_147_483_647, description='跳过记录数，默认从第 0 条开始。')]
UserKind = Annotated[Literal['all', 'registered', 'guest'],
                     Query(description='账号类型：all 全部，registered 正式，guest 体验。')]
UserSearch = Annotated[str, Query(max_length=100, description='按显示名称或正式账号邮箱搜索。')]
CourseSearch = Annotated[str, Query(max_length=100, description='按课程名称、教师或账号显示名称搜索。')]
OwnerId = Annotated[str, Path(min_length=1, max_length=32, description='课程列表返回的 ownerId。')]
ManagedCourseId = Annotated[str, Path(min_length=1, max_length=64, description='同一行课程返回的 id。')]
ADMIN_TOKEN_PATTERN = re.compile(r'adm_[A-Za-z0-9_-]{43}')


def unauthorized(message: str) -> HTTPException:
    """返回后台统一认证失败响应。"""
    return HTTPException(401, message, headers={'WWW-Authenticate': 'Bearer'})


def authenticate_admin(
    db: DB, credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(admin_bearer)],
) -> tuple[AdminAccount, AdminSession]:
    """按摘要和到期时间验证专用的管理令牌。"""
    if credentials and ADMIN_TOKEN_PATTERN.fullmatch(credentials.credentials):
        row = db.execute(select(AdminAccount, AdminSession).join(
            AdminSession, AdminSession.admin_id == AdminAccount.id,
        ).where(AdminSession.digest == token_digest(credentials.credentials),
                AdminSession.expires_at > utcnow())).first()
        if row is not None:
            admin, session = row
            return admin, session
    raise unauthorized('请登录管理后台，或管理会话已经过期')


AdminIdentity = Annotated[tuple[AdminAccount, AdminSession], Depends(authenticate_admin)]


def identity_view(admin: AdminAccount) -> dict:
    """只返回管理员的公开身份字段。"""
    return {'id': admin.id, 'username': admin.username, 'displayName': admin.display_name}


@router.post(
    '/auth/login', summary='登录管理后台', response_model=schema.AdminLoginOut,
    responses={429: ERROR_RESPONSES[429]},
)
def login(body: schema.AdminLoginInput, request: Request, db: DB) -> dict:
    """验证管理账号，创建独立的限时令牌并仅保存令牌摘要。"""
    username = normalize_admin_username(body.username)
    rate(request, 'admin-login-ip', request.client.host if request.client else 'unknown', 20)
    rate(request, 'admin-login-account', username, 8)
    admin = db.scalar(select(AdminAccount).where(AdminAccount.username == username))
    encoded = admin.password_hash if admin else request.app.state.dummy_hash
    valid = check_password(body.password.get_secret_value(), encoded)
    if admin is None or not valid:
        raise unauthorized('管理员用户名或密码错误')

    now = utcnow()
    expiry = now + timedelta(hours=request.app.state.settings.admin_session_hours)
    token = 'adm_' + secrets.token_urlsafe(32)
    db.execute(delete(AdminSession).where(AdminSession.expires_at <= now))
    db.add(AdminSession(digest=token_digest(token), admin_id=admin.id, expires_at=expiry))
    return {'accessToken': token, 'expiresAt': iso(expiry), 'admin': identity_view(admin)}


@router.get('/auth/me', summary='查询管理员身份', response_model=schema.AdminIdentityOut)
def me(identity: AdminIdentity) -> dict:
    """查询当前有效管理会话的管理员身份。"""
    admin, _session = identity
    return identity_view(admin)


@router.post('/auth/logout', summary='退出管理后台', status_code=204)
def logout(identity: AdminIdentity, db: DB) -> Response:
    """撤销本次请求使用的管理令牌。"""
    _admin, session = identity
    db.execute(delete(AdminSession).where(AdminSession.digest == session.digest))
    return Response(status_code=204)


def count_records(model, *conditions):
    """在一条看板 SQL 中组合各个表的独立计数。"""
    return select(func.count()).select_from(model).where(*conditions).scalar_subquery()


@router.get('/overview', summary='查询全站数据概览', response_model=schema.AdminOverviewOut)
def overview(_identity: AdminIdentity, db: DB) -> dict:
    """在同一查询内统计各类学习账号、课程、资料及未删除的题目。"""
    registered, guest, active, archived, materials, questions = db.execute(select(
        count_records(User, User.is_guest.is_(False)),
        count_records(User, User.is_guest.is_(True)),
        count_records(Course, Course.archived.is_(False)),
        count_records(Course, Course.archived.is_(True)),
        count_records(Material),
        count_records(Question, Question.deleted_at.is_(None)),
    )).one()
    return {
        'users': registered + guest, 'registeredUsers': registered, 'guestUsers': guest,
        'courses': active + archived, 'activeCourses': active, 'archivedCourses': archived,
        'materials': materials, 'questions': questions,
    }


def user_view(user: User) -> dict:
    """仅输出管理列表所需的用户资料，并隐藏体验账号的内部邮箱。"""
    return {
        'id': user.id, 'name': user.name, 'email': '' if user.is_guest else user.email,
        'isGuest': user.is_guest, 'emailVerified': user.email_verified, 'createdAt': iso(user.created_at),
    }


@router.get('/users', summary='分页查询学习账号', response_model=schema.AdminPage[schema.AdminUserOut])
def users(
    _identity: AdminIdentity, db: DB, q: UserSearch = '', kind: UserKind = 'all',
    limit: PageLimit = 20, offset: PageOffset = 0,
) -> dict:
    """按类别和关键词查询学习账号，搜索邮箱只匹配正式账号。"""
    statement = select(User)
    keyword = q.strip().lower()
    if keyword:
        name_match = func.lower(User.name).contains(keyword, autoescape=True)
        email_match = func.lower(User.email).contains(keyword, autoescape=True)
        statement = statement.where(name_match | (User.is_guest.is_(False) & email_match))
    if kind != 'all':
        statement = statement.where(User.is_guest.is_(kind == 'guest'))
    return paginated(db, statement.order_by(User.created_at.desc(), User.id.desc()), limit, offset, user_view)


def course_view(course: Course, owner_name: str) -> dict:
    """返回课程列表与状态操作共用的公开字段。"""
    return {
        'id': course.id, 'name': course.name, 'teacher': course.teacher, 'ownerId': course.user_id,
        'ownerName': owner_name, 'archived': course.archived, 'createdAt': iso(course.created_at),
    }


@router.get('/courses', summary='分页查询课程', response_model=schema.AdminPage[schema.AdminCourseOut])
def courses(
    _identity: AdminIdentity, db: DB, q: CourseSearch = '', status: CourseStatus = 'all',
    limit: PageLimit = 20, offset: PageOffset = 0,
) -> dict:
    """按归档状态和关键词查询课程，随行返回学习账号显示名称。"""
    statement = select(Course).join(Course.owner).options(contains_eager(Course.owner).load_only(User.name))
    keyword = q.strip().lower()
    if keyword:
        statement = statement.where(
            func.lower(Course.name).contains(keyword, autoescape=True)
            | func.lower(Course.teacher).contains(keyword, autoescape=True)
            | func.lower(User.name).contains(keyword, autoescape=True),
        )
    if status != 'all':
        statement = statement.where(Course.archived.is_(status == 'archived'))
    statement = statement.order_by(Course.created_at.desc(), Course.user_id.desc(), Course.id.desc())
    return paginated(db, statement, limit, offset, lambda course: course_view(course, course.owner.name))


@router.patch(
    '/courses/{owner_id}/{course_id}', summary='归档或恢复指定课程', response_model=schema.AdminCourseOut,
    responses={404: {'model': ERROR_RESPONSES[404]['model'], 'description': '课程或所属账号不存在。'}},
)
def change_course_status(
    owner_id: OwnerId, course_id: ManagedCourseId, body: schema.AdminArchiveInput,
    identity: AdminIdentity, db: DB,
) -> dict:
    """锁定指定账号的课程，在同一事务内更新状态并写入一条审计记录。"""
    course = db.scalar(select(Course).where(
        Course.user_id == owner_id, Course.id == course_id,
    ).with_for_update())
    if course is None:
        raise HTTPException(404, '课程不存在')

    if course.archived != body.archived:
        admin, _session = identity
        course.archived = body.archived
        db.add(AdminAuditLog(
            admin_id=admin.id, admin_name=admin.display_name,
            action='course.archive' if body.archived else 'course.restore',
            owner_id=course.user_id, course_id=course.id, course_name=course.name,
        ))
        db.flush()
    return course_view(course, course.owner.name)


def audit_view(record: AdminAuditLog) -> dict:
    """返回审计快照的公开字段。"""
    return {
        'id': record.id, 'adminName': record.admin_name, 'action': record.action,
        'ownerId': record.owner_id, 'courseId': record.course_id, 'courseName': record.course_name,
        'createdAt': iso(record.created_at),
    }


@router.get('/audit', summary='分页查询课程操作审计', response_model=schema.AdminPage[schema.AdminAuditOut])
def audit(_identity: AdminIdentity, db: DB, limit: PageLimit = 20, offset: PageOffset = 0) -> dict:
    """从最近到最早查询课程状态变更记录。"""
    statement = select(AdminAuditLog).order_by(AdminAuditLog.created_at.desc(), AdminAuditLog.id.desc())
    return paginated(db, statement, limit, offset, audit_view)
