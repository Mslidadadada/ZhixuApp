"""在已迁移的知序数据库创建管理员。"""
import argparse
from getpass import getpass
import os
import sys

from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.admin_accounts import create_admin_account
from app.config import Settings
from app.database import Database


def main() -> int:
    """从隐藏提示或进程环境读入密码并创建账号。"""
    parser = argparse.ArgumentParser(description='创建知序管理账号')
    parser.add_argument('--username', required=True, help='登录用户名')
    parser.add_argument('--display-name', required=True, help='界面显示名称')
    args = parser.parse_args()

    password = os.getenv('ZHIXU_ADMIN_PASSWORD')
    if password is None:
        if not sys.stdin.isatty():
            parser.error('非交互运行请在当前进程环境设置 ZHIXU_ADMIN_PASSWORD')
        password = getpass('管理密码：')
        if password != getpass('确认管理密码：'):
            parser.error('两次输入的密码不一致')

    database = Database(Settings())
    try:
        with database.sessions.begin() as db:
            admin = create_admin_account(db, args.username, password, args.display_name)
    except ValueError as exc:
        parser.error(str(exc))
    except IntegrityError:
        print('创建失败：管理员用户名已存在', file=sys.stderr)
        return 1
    except SQLAlchemyError:
        print('创建失败：请检查数据库配置及 Alembic 迁移版本', file=sys.stderr)
        return 1
    finally:
        database.close()
    print(f'已创建管理员 {admin.username}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
