"""独立管理账号的凭据创建规则。"""
import re

from sqlalchemy.orm import Session

from .models import AdminAccount
from .security import hash_password


def normalize_admin_username(username: str) -> str:
    """按统一规则去除首尾空白并转成小写。"""
    return username.strip().lower()


def create_admin_account(db: Session, username: str, password: str, display_name: str) -> AdminAccount:
    """校验管理员资料并写入加盐密码哈希，由调用方提交事务。"""
    username = normalize_admin_username(username)
    display_name = display_name.strip()
    if not re.fullmatch(r'[a-z0-9][a-z0-9_.-]{2,63}', username):
        raise ValueError('用户名须以英文字母或数字开头，长度 3–64 位，可含点、下划线或连字符')
    if not 1 <= len(display_name) <= 60:
        raise ValueError('显示名称长度须为 1–60 个字符')
    if not 12 <= len(password) <= 128 or not password.strip():
        raise ValueError('密码须为 12–128 个字符，且至少有一个非空白字符')
    admin = AdminAccount(username=username, display_name=display_name, password_hash=hash_password(password))
    db.add(admin)
    db.flush()
    return admin
