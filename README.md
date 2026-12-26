# 知序 AI 学习空间

知序把课程资料、知识星图、错题证据卡、复习计划和学习报告连在一起。错题提交后，系统按前置依赖和近期作答证据选择复习位置，并生成带理由的计划。管理端包含用户与课程管理、审计及 ECharts 总览。

## 本机运行

- [学生端](./frontend/readme.md) 在 frontend 目录执行 npm ci 和 npm run dev。
- [管理端](./admin-system/README.md) 在 admin-system/admin 目录执行 npm ci 和 npm run dev，默认端口为 5180。
- [FastAPI 后端](./admin-system/backend/README.md) 在 admin-system/backend 目录准备 Python 虚拟环境和本地独立 MySQL 库，从 .env.example 创建 .env，安装 requirements.lock.txt，执行 python -m alembic upgrade head 后再执行 python -m uvicorn app.main:app --host 127.0.0.1 --port 8001。
- 管理账号按管理端运行说明另行创建。

## 验证

学生端和管理端各执行 npm run build。后端安装开发依赖后在后端目录执行 python -m pytest，默认使用隔离测试库。[接口参考](./admin-system/backend/docs/API_REFERENCE.md)及 [RAG 对照评测](./admin-system/verification/rag-eval/README.md)随仓库提供。
