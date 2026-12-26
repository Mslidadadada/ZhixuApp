"""用临时 SQLite 与虚构数据在本机预览知序后台。"""

import argparse
from getpass import getpass
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi.staticfiles import StaticFiles
from sqlalchemy import URL, create_engine, event
import uvicorn

from app.admin_accounts import create_admin_account
from app.config import Settings
from app.database import Database
from app.main import create_app
from app.models import Base, Course, User
from app.seed import seed_user


ADMIN_DIST = Path(__file__).resolve().parents[2] / "admin" / "dist"


def demo_database(path):
    """每次预览创建临时数据库，启用与业务库一致的外键检查。"""
    engine = create_engine(URL.create("sqlite", database=str(path)))

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _):
        """让本地预览执行关联完整性检查。"""
        connection.execute("PRAGMA foreign_keys=ON")

    database = Database(engine=engine)
    try:
        Base.metadata.create_all(engine)
    except Exception:
        database.close()
        raise
    return database


def seed_preview(database, username, password):
    """创建管理员和带有固定示例内容的虚构学习账号。"""
    with database.sessions.begin() as db:
        create_admin_account(db, username, password, "预览管理员")
        learner = User(email="learner@example.test", name="林同学", email_verified=True)
        guest = User(email="guest@example.test", name="体验同学", is_guest=True)
        db.add_all([learner, guest])
        db.flush()
        seed_user(db, learner.id)
        db.add(Course(user_id=guest.id, id="linear", name="线性代数（体验）", teacher="示例教师", archived=True))


def main():
    """从回环地址启动独立预览，结束时清理临时数据。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8001, help="监听端口，默认 8001")
    parser.add_argument("--username", default="demo-admin", help="管理员用户名，默认 demo-admin")
    parser.add_argument("--serve-ui", action="store_true", help="同时提供相邻 admin/dist 中的生产前端")
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("端口必须在 1 到 65535 之间")
    if args.serve_ui and not (ADMIN_DIST / "index.html").is_file():
        parser.error("请先在 admin 目录运行 npm ci 和 npm run build。")

    password = os.environ.pop("ZHIXU_ADMIN_PASSWORD", "")
    if not password:
        password = getpass("输入预览管理员密码：")
        if password != getpass("再次输入密码："):
            parser.error("两次输入的密码不一致。")

    with TemporaryDirectory(prefix="zhiqu-admin-demo-") as scratch:
        database = demo_database(Path(scratch) / "preview.sqlite3")
        try:
            try:
                seed_preview(database, args.username, password)
            except ValueError as error:
                parser.error(str(error))
            settings = Settings(ai_base_url="", ai_api_key="", ai_model="",
                ai_vision_base_url="", ai_vision_api_key="", ai_vision_model="",
                smtp_username="", smtp_password="", smtp_from="", verification_secret="")
            app = create_app(settings, database=database)
            if args.serve_ui:
                app.mount("/", StaticFiles(directory=ADMIN_DIST, html=True), name="admin-ui")
            uvicorn.run(app, host="127.0.0.1", port=args.port)
        finally:
            database.close()


if __name__ == "__main__":
    main()
