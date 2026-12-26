# 知序后台管理系统

- **管理端**位于 admin，使用 vue-element-admin 布局、Vue 2.7、Element UI、TypeScript、Tailwind CSS 和 Vite。
- **后端**位于 backend，沿用知序 FastAPI、SQLAlchemy 和 MySQL，并提供管理接口。
- 管理员可以查看运营概览，按关键词和账号类型检索用户，筛选课程并归档或恢复，以及查看课程操作记录。课程使用所属账号 ID 和课程 ID 定位。

## 本机预览

在本目录运行 `./start-preview.ps1`。预览启动后，在浏览器打开 `http://127.0.0.1:8001`。用户名为 `demo-admin`，密码由启动者设定，长度为 12–128 个字符。预览使用临时 SQLite 和虚构用户、课程。退出进程后会清除预览数据。

如需全新安装和构建，可按以下步骤操作。

~~~powershell
Set-Location admin
npm.cmd ci
npm.cmd run build
Set-Location ../backend
python -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -r requirements.lock.txt
& .\.venv\Scripts\python.exe -m scripts.admin_demo --serve-ui
~~~

## 接入 MySQL

在 backend 目录从 `.env.example` 新建自己的 `.env`，填写要接入的 MySQL 数据库和应用账号。首次接入时先为副本配置独立测试库。数据库已有的数据会在管理端列表和概览中显示。

~~~powershell
& .\.venv\Scripts\python.exe -m alembic upgrade head
& .\.venv\Scripts\python.exe -m scripts.create_admin --username operations --display-name 运营管理员
& .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8001
~~~

另开终端，在 admin 目录运行 `npm.cmd ci` 和 `npm.cmd run dev`，打开 `http://127.0.0.1:5180`。开发服务器将 `/api` 代理到本地 FastAPI。生产环境可在同一站点提供 `admin/dist`，并将 `/api` 反向代理到 FastAPI。

管理员身份和会话与学生账号独立。默认管理会话有效期为 8 小时，可通过 `ADMIN_SESSION_HOURS` 调整。后台登出会撤销当前会话。课程归档和恢复只更新状态，操作人、时间和课程标识会写入审计记录。管理员密码由命令行交互设置。

## 验证

- 管理端在 admin 中运行 `npm.cmd run typecheck` 或 `npm.cmd run build`。
- 后端在 backend 中运行 `& './.venv/Scripts/python.exe' -m pytest`。常规回归默认使用 SQLite，独立 MySQL 回归由现有 `RUN_MYSQL_TESTS` 等配置显式启用。
- 访问 `http://127.0.0.1:8001/docs` 查看 FastAPI 接口文档。
