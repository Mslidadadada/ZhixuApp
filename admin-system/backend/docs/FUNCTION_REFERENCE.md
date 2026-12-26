# 函数用途索引

由当前源码生成；参数 description 请同时查看接口参考和 /docs。

## app/admin.py

| 函数及参数 | 用途 | 源码行 |
| --- | --- | --- |
| `unauthorized(message: str)` | 返回后台统一认证失败响应。 | 41 |
| `authenticate_admin(db: DB, credentials: Annotated[HTTPAuthorizationCredentials \| None, Depends(admin_bearer)])` | 按摘要和到期时间验证专用的管理令牌。 | 46 |
| `identity_view(admin: AdminAccount)` | 只返回管理员的公开身份字段。 | 64 |
| `login(body: schema.AdminLoginInput, request: Request, db: DB)` | 验证管理账号，创建独立的限时令牌并仅保存令牌摘要。 | 73 |
| `me(identity: AdminIdentity)` | 查询当前有效管理会话的管理员身份。 | 93 |
| `logout(identity: AdminIdentity, db: DB)` | 撤销本次请求使用的管理令牌。 | 100 |
| `count_records(model, *conditions)` | 在一条看板 SQL 中组合各个表的独立计数。 | 107 |
| `overview(_identity: AdminIdentity, db: DB)` | 在同一查询内统计各类学习账号、课程、资料及未删除的题目。 | 113 |
| `user_view(user: User)` | 仅输出管理列表所需的用户资料，并隐藏体验账号的内部邮箱。 | 130 |
| `users(_identity: AdminIdentity, db: DB, q: UserSearch='', kind: UserKind='all', limit: PageLimit=20, offset: PageOffset=0)` | 按类别和关键词查询学习账号，搜索邮箱只匹配正式账号。 | 139 |
| `course_view(course: Course, owner_name: str)` | 返回课程列表与状态操作共用的公开字段。 | 155 |
| `courses(_identity: AdminIdentity, db: DB, q: CourseSearch='', status: CourseStatus='all', limit: PageLimit=20, offset: PageOffset=0)` | 按归档状态和关键词查询课程，随行返回学习账号显示名称。 | 164 |
| `change_course_status(owner_id: OwnerId, course_id: ManagedCourseId, body: schema.AdminArchiveInput, identity: AdminIdentity, db: DB)` | 锁定指定账号的课程，在同一事务内更新状态并写入一条审计记录。 | 187 |
| `audit_view(record: AdminAuditLog)` | 返回审计快照的公开字段。 | 210 |
| `audit(_identity: AdminIdentity, db: DB, limit: PageLimit=20, offset: PageOffset=0)` | 从最近到最早查询课程状态变更记录。 | 220 |

## app/admin_accounts.py

| 函数及参数 | 用途 | 源码行 |
| --- | --- | --- |
| `normalize_admin_username(username: str)` | 按统一规则去除首尾空白并转成小写。 | 10 |
| `create_admin_account(db: Session, username: str, password: str, display_name: str)` | 校验管理员资料并写入加盐密码哈希，由调用方提交事务。 | 15 |

## app/assistant.py

| 函数及参数 | 用途 | 源码行 |
| --- | --- | --- |
| `review_coach(body: CoachRequest, request: Request, user: CurrentUser, db: DB)` | 按近期错题定位薄弱点并保存当时的建议，可稍后回看。 | 28 |
| `review_coach_history(user: CurrentUser, db: DB, courseId: OptionalCourse=None, limit: Limit=10, offset: Offset=0)` | 按生成时间倒序返回本人复习建议快照，可筛选一门课程。 | 44 |
| `confirm_coach_plan(body: CoachConfirm, user: CurrentUser, db: DB)` | 点击确认后保存习题计划，重复确认相同题目和时长返回同一计划。 | 57 |
| `workspace_guide(body: GuideAsk, request: Request, user: CurrentUser, db: DB)` | 按当前页面和本人课程提供操作帮助，可调用资料状态、题库状态与操作手册工具。 | 64 |
| `ask(body: Ask, request: Request, user: CurrentUser, db: DB)` | 按课程或指定资料提供问答、知识点梳理、练习和拓展，保存回答与原文引用。 | 87 |
| `prepare_chat_questions(chat_id: Annotated[str, Path(min_length=1, max_length=32, description='本人问答历史的记录 ID。')], request: Request, user: CurrentUser, db: DB)` | 根据旧回复及其原文引用整理并保存单选题草稿，题库仍由用户确认后导入。 | 114 |
| `ask_image(request: Request, user: CurrentUser, db: DB, courseId: Annotated[str, Form(min_length=1, max_length=64, description='本人课程 ID，用于限定资料检索范围。')], image: Annotated[UploadFile, File(description='单张静态 PNG、JPEG 或 WebP 图片，最多 5 MB，边长不超过 4096 像素。')], question: Annotated[str, Form(max_length=2000 - len(IMAGE_QUESTION_PREFIX), description='可选的图片问题，留空则解释图片中的内容与知识点。')]='', requestId: Annotated[str \| None, Form(min_length=1, max_length=64, pattern='^[A-Za-z0-9_-]+$', description='可选的重试标识，同一账号、课程及问题重复提交时复用问答记录。')]=None)` | 识别图片并结合本人课程原文回答。历史保存问题、回答和引文，图片用于本次识别。 | 154 |
| `draft_node(db, user_id, course_id, node_id)` | 读取当前课程指定节点的最新出题主题和说明。 | 191 |
| `practice_drafts(body: PracticeDraftRequest, request: Request, user: CurrentUser, db: DB)` | 选取指定知识点的课程资料片段，返回带可核对引用的草稿供用户确认。 | 211 |
| `history(user: CurrentUser, db: DB, courseId: RequiredCourse, limit: Limit=50, offset: Offset=0)` | 返回本人指定课程的持久化问答，按时间倒序；sources 是当时引用快照。 | 281 |

## app/auth.py

| 函数及参数 | 用途 | 源码行 |
| --- | --- | --- |
| `session_result(db, user, hours)` | 生成随机登录令牌，保存摘要与到期时间，并构造前端登录响应；提交事务由请求依赖管理。 | 25 |
| `create_user(db, email, password, name, guest=False, seed=False, email_verified=False)` | 通过 ORM 创建用户、哈希密码，并按显式 seed 选择是否导入样例；不自行提交外层事务。 | 35 |
| `email_code(body: EmailCodeRequest, request: Request, db: DB)` | 给未注册邮箱发六位验证码；60 秒重发、五分钟有效，每邮箱每小时最多五次，不返回验证码。 | 52 |
| `password_reset_code(body: PasswordResetCodeRequest, request: Request, db: DB, background: BackgroundTasks)` | 统一返回受理提示，只有已验证登录邮箱的正式账号收到邮件。 | 64 |
| `password_reset(body: PasswordReset, request: Request, db: DB)` | 同一事务内消费重置码、更新密码哈希、撤销账号的所有登录会话。 | 81 |
| `register(body: Register, request: Request, db: DB)` | 验证同一邮箱的有效验证码后创建账号并登录；验证码成功只用一次，不接受省略或绕过验证。 | 108 |
| `login(body: Credentials, request: Request, db: DB)` | 查询用户并校验密码哈希，成功后返回会话令牌和资料；错误账号/密码统一返回 401。 | 134 |
| `demo(request: Request, db: DB)` | 为本次访问创建独立样例空间和 24 小时会话；不是共享公共账号，关闭体验入口时返回 403。 | 160 |
| `logout(user: CurrentUser, db: DB, credentials: Annotated[HTTPAuthorizationCredentials, Depends(bearer)])` | 撤销请求头中的当前令牌，成功返回 204 无正文；不会清空学习数据或其他设备会话。 | 181 |
| `me(user: CurrentUser)` | 校验当前令牌并返回用户身份及资料，适用于刷新页面后的会话恢复。 | 199 |
| `get_profile(user: CurrentUser)` | 返回当前账号的姓名、专业、年级、联系邮箱和动画/提醒偏好。 | 216 |
| `update_profile(body: ProfilePatch, user: CurrentUser, db: DB)` | 只修改请求中出现的字段；省略表示不修改，null 和空对象会被拒绝。联系邮箱不改变登录邮箱。 | 233 |

## app/chat_quiz.py

| 函数及参数 | 用途 | 源码行 |
| --- | --- | --- |
| `requests_quiz(question: str)` | 仅将明确要求编写或提供新题目的语句判定为出题请求。 | 55 |
| `can_prepare_questions(turn)` | 判断旧聊天是否包含带课程原文的练习，可以整理为题库题目。 | 67 |
| `parse_chat_quiz(reply: str, sources: list[dict])` | 保留可读回答，把通过校验的单选题转换为现有题库接口格式。 | 72 |

## app/config.py

| 函数及参数 | 用途 | 源码行 |
| --- | --- | --- |
| `Settings.__post_init__(self)` | 校验 MySQL 端口、库名、会话时长和 AI 配置，发现无效配置时尽早报错。 | 46 |
| `Settings.database_url(self)` | 使用 SQLAlchemy URL.create 构造 MySQL 连接信息，正确处理密码中的特殊字符。 | 76 |
| `Settings.ai_enabled(self)` | 仅在模型地址、密钥和模型名同时配置时返回 true。 | 84 |
| `Settings.vision_base_url(self)` | 使用专用图片模型地址，留空时复用文字问答的 API 地址。 | 89 |
| `Settings.vision_api_key(self)` | 为图片模型取授权密钥，主密钥仅用于原地址。 | 94 |
| `Settings.vision_model(self)` | 优先使用指定的图片模型，DeepSeek 官方地址默认使用 deepseek-flash。 | 101 |
| `Settings.vision_enabled(self)` | 确认图片模型地址、密钥和模型名均可用。 | 111 |
| `Settings.smtp_ready(self)` | 只有发件地址、SMTP 授权码与持久化验证码密钥齐备时允许真实发信。 | 116 |

## app/course_knowledge.py

| 函数及参数 | 用途 | 源码行 |
| --- | --- | --- |
| `ManualGraph.relationships_valid(self)` | 在写库前检查节点唯一性和有向无环关系，避免部分保存。 | 43 |
| `graph_view(course, user, db)` | 读取本课程节点、配置和任务状态，不在读取时创建示例数据。 | 108 |
| `course_graph(course_id: CourseId, user: CurrentUser, db: DB)` | 只读取已存在且属于当前账号的课程；新课程返回空节点，允许稍后再配置。 | 132 |
| `save_course_graph(course_id: CourseId, body: ManualGraph, user: CurrentUser, db: DB)` | 在课程行锁与同一事务内保存知识点、先后关系和任务关联；版本冲突不覆盖旧图。 | 138 |

## app/data_api.py

| 函数及参数 | 用途 | 源码行 |
| --- | --- | --- |
| `export_data(user: CurrentUser, db: DB)` | 下载课程、解析文字、任务、作答、设置、问答和复习建议的 JSON，不含原文件二进制、题库、图谱、密码或令牌。 | 29 |
| `export_data.rows(model, render)` | 查询当前账号指定模型的记录，并使用传入的序列化函数转换成导出结构。 | 31 |
| `reset_data(body: Reset, user: CurrentUser, db: DB)` | 必须提供指定 confirm 文字；删除当前账号学习数据，保留账号和偏好。只有 seedDemo=true 才重建样例。 | 55 |

## app/database.py

| 函数及参数 | 用途 | 源码行 |
| --- | --- | --- |
| `Database.__init__(self, settings=None, *, engine=None)` | 创建 MySQL 引擎、连接池及每请求 Session 工厂；engine 参数只用于显式测试注入。 | 7 |
| `Database.close(self)` | 释放数据库引擎的连接池资源。 | 15 |

## app/dependencies.py

| 函数及参数 | 用途 | 源码行 |
| --- | --- | --- |
| `session_dependency(request: Request)` | 为请求提供事务 Session，成功时在响应发送前提交，异常时回滚，并关闭连接。 | 19 |
| `authenticate(db: DB, credentials: Annotated[HTTPAuthorizationCredentials \| None, Depends(bearer)])` | 读取 Bearer 令牌，按摘要和有效期查找会话，返回当前用户；无效时抛出 401。 | 38 |
| `own(db, model, user_id, resource_id)` | 按用户 ID 与资源 ID 检查所有权，找不到或无权访问统一返回 404。 | 51 |
| `paginated(db, statement, limit, offset, render)` | 执行分页查询和总数统计，使用 render 将每条 ORM 记录转为响应字典。 | 59 |
| `enforce_limit(db, model, user_id, maximum)` | 检查当前账号某类资源的数量上限，超额返回 409。 | 67 |
| `rate(request, category, key, limit)` | 将请求类别与账号/IP 交给进程内限流器，超限返回 429。 | 73 |

## app/image_questions.py

| 函数及参数 | 用途 | 源码行 |
| --- | --- | --- |
| `image_data_url(file: BinaryIO)` | Decode and re-encode validated pixels before sending to the model. | 49 |
| `parse_model_json(schema, value)` | Validate the JSON object returned by either model. | 77 |
| `answer_image_question(settings, question: str, image_url: str, materials: list[dict])` | Read the image, search owned course materials, and return validated citations. | 89 |

## app/knowledge_groups.py

| 函数及参数 | 用途 | 源码行 |
| --- | --- | --- |
| `group_rows(db, user_id, course_id)` | 读取当前用户当前课程的大知识点，保持用户保存的顺序。 | 11 |
| `group_unassigned(groups, nodes)` | 为无归属历史节点每六点生成一个稳定临时组；已有大知识点和节点 ID 保持原样。 | 18 |
| `validate_membership(groups, nodes)` | 验证每个知识点归属本次课程大知识点，每组最多六点；保存前调用保证事务完整。 | 36 |

## app/learning_activity.py

| 函数及参数 | 用途 | 源码行 |
| --- | --- | --- |
| `check_in_state(day, checked, created=False)` | 用同一条今日寄语构造签到状态，供弹窗和助手共享。 | 53 |
| `check_in_status(user: CurrentUser, db: DB)` | 查询本人北京时间当天是否签到。 | 61 |
| `check_in(user: CurrentUser, db: DB)` | 按账号和北京时间日期去重，重复请求返回今天的同一条寄语。 | 68 |
| `make_up(body: MakeUp, user: CurrentUser, db: DB)` | 为过去六天中的一个漏签日期使用一张补签卡。 | 82 |
| `utc_boundary(day)` | 把北京时间日期的零点转换为数据库使用的无时区 UTC 时间。 | 87 |
| `activity_dates(db, users, start=None, end=None, *, include_makeup=True)` | 以签到、作答和完成任务的日期并集统计学习天数。 | 92 |
| `activity_dates.local_date(column)` | 选择当前数据库支持的固定 UTC+8 日期转换。 | 94 |
| `achievements(user: CurrentUser, db: DB)` | 统计本人累计活动天数、签到天数和任务完成情况。 | 115 |
| `ranking_activity(db, users, start, end)` | 同一区间按学习日、已完成任务、作答数依次提供排行指标。 | 141 |

## app/mailer.py

| 函数及参数 | 用途 | 源码行 |
| --- | --- | --- |
| `send_registration_email(settings, recipient, code)` | 向 recipient 发送注册验证码；code 为 6 位字符串，失败时交由调用方统一处理。 | 9 |
| `send_password_reset_email(settings, recipient, code)` | 发送只用于重置密码的邮箱验证码。 | 15 |
| `_send_verification_email(settings, recipient, code, subject, action, instructions)` | 使用相同 SMTP 配置发送不同用途的验证码。 | 21 |

## app/main.py

| 函数及参数 | 用途 | 源码行 |
| --- | --- | --- |
| `create_app(settings=None, *, database=None)` | 组装应用、依赖、错误处理、CORS 和业务路由；database 仅支持测试显式注入。 | 30 |
| `create_app.lifespan(app)` | 启动时验证 MySQL 迁移版本与数据包大小，关闭时释放运行引擎。 | 37 |
| `create_app.metadata(request: Request, call_next)` | 为请求附加追踪 ID，限制声明的请求大小，并给 API 响应加防嗅探与禁缓存头。 | 84 |
| `create_app.http_error(request, exc)` | 将 HTTP 错误转换为统一 error/requestId JSON，保留认证及重试响应头。 | 106 |
| `create_app.validation_error(request, exc)` | 返回 422 字段校验说明，不回显密码等原始输入值。 | 115 |
| `create_app.database_error(request, exc)` | 将 ORM/数据库故障转换为 503；服务端日志只记录类型与请求 ID，不泄露 SQL 参数。 | 124 |
| `create_app.health(db: DB)` | 执行轻量数据库查询，返回连接状态、服务版本和问答模式；无需登录。 | 142 |
| `create_app.api_index()` | 为直接访问 API 前缀的用户显示交互文档与健康检查入口，不读取业务数据。 | 152 |

## app/models.py

| 函数及参数 | 用途 | 源码行 |
| --- | --- | --- |
| `utcnow()` | 生成表示 UTC 的无时区 datetime，供 MySQL DATETIME(6) 一致存储。 | 11 |
| `new_id()` | 生成 32 位随机十六进制资源 ID，不使用可猜测的自增业务 ID。 | 16 |

## app/notifications.py

| 函数及参数 | 用途 | 源码行 |
| --- | --- | --- |
| `notification_view(row, task_done)` | Return persisted snapshots with current task completion status. | 50 |
| `record_notification(db, task, kind)` | Deduplicate each reminder time, and completion once, inside the task transaction. | 56 |
| `notifications(user: CurrentUser, db: DB, limit: Limit=50, offset: Offset=0)` | 分页返回本人到期与完成记录；已完成记录继续保留，可在重新登录后读取。 | 78 |
| `read_all(user: CurrentUser, db: DB)` | 仅修改本人未读记录，并在事务提交后通知当前账号的其他页面刷新。 | 90 |
| `read_notification(notification_id: Annotated[str, Path(min_length=1, max_length=64, description='提醒 ID。')], body: ReadRequest, user: CurrentUser, db: DB)` | 按账号检查提醒所有权；重复标已读是幂等操作。 | 99 |
| `scan_due(database)` | Run synchronous ORM work in a worker thread; lock each task before checking completion. | 108 |
| `session_user(database, digest)` | Open a fresh short transaction so logout/expiry is visible on every check. | 125 |
| `NotificationHub.__init__(self)` | Initialize connection ownership and per-connection send locks. | 133 |
| `NotificationHub.send(self, ws, payload)` | Serialize bounded sends so one slow connection cannot stall other users. | 138 |
| `NotificationHub.broadcast(self, user_id, event='notifications.changed')` | Notify only connections authenticated as this user. | 145 |
| `NotificationHub.publish(self, users, event='notifications.changed')` | Schedule after-commit signals from synchronous request worker threads. | 155 |
| `NotificationHub.close(self)` | Close active sockets during application shutdown. | 161 |
| `notification_scheduler(app)` | Poll durable due tasks and expire logged-out sockets, without blocking the event loop. | 169 |
| `notification_socket(ws: WebSocket)` | Authenticate in the first frame within five seconds; never accept URL credentials. | 190 |

## app/practice_drafts.py

| 函数及参数 | 用途 | 源码行 |
| --- | --- | --- |
| `GeneratedQuestion.validate_text(self)` | 拒绝重复选项、只有标点的题干及不能编码的文字。 | 52 |
| `_normalized(text)` | 折叠大小写、全半角和空白差异。 | 75 |
| `_unique_json_object(pairs)` | 拒绝同一 JSON 对象内重复的属性。 | 80 |
| `_reject_non_json_constant(_)` | 拒绝 Python JSON 解码器额外允许的 NaN 和 Infinity。 | 88 |
| `generate_practice_drafts(settings, node_id, point, description, sources, count, excluded_titles, *, original_title=None)` | 校验模型草稿，并仅依据服务端编号附上原文证据。 | 93 |

## app/question_import.py

| 函数及参数 | 用途 | 源码行 |
| --- | --- | --- |
| `fingerprint(title: str, options: list[str])` | 比较题干与选项，统一全半角、首尾空白和换行格式，忽略选项顺序。 | 40 |
| `fingerprint.comparable_text(text: str)` | 转换用于查重的字符形式，不改写题目原文。 | 42 |
| `locked_course_questions(db, user_id: str, course_id: str)` | 手动创建和批量导入共用账号行锁，在锁内读取当前课程题目。 | 49 |
| `locked_question_keys(db, user_id: str, course_id: str)` | 获取账号行锁后构造标准查重指纹。 | 56 |
| `active_question_count(db, user_id: str)` | 仅统计当前仍在题库中的题目，供手动创建和批量导入检查数量上限。 | 61 |
| `import_questions(course_id: CourseId, body: QuestionImport, user: CurrentUser, db: DB)` | 向本人课程追加题目，同题干、同选项的题目跳过，原题和作答保留。 | 68 |

## app/question_links.py

| 函数及参数 | 用途 | 源码行 |
| --- | --- | --- |
| `require_node(db, user_id, course_id, node_id)` | 只返回指定账号、课程下的节点，避免跨课程关联。 | 10 |
| `question_fields(db, user_id, course_id, body)` | 生成与 ORM 一致的字段，并将节点名称作为历史快照。 | 18 |
| `verified_evidence(material, evidence)` | 核对 UTF-16 偏移和原文，使用服务器记录的资料名及页码。 | 44 |

## app/question_similarity.py

| 函数及参数 | 用途 | 源码行 |
| --- | --- | --- |
| `normalized_title(title)` | 折叠大小写、全半角、空白及句末标点。 | 17 |
| `title_profile(title)` | 保留数字、公式运算符和否定等条件，用字符片段过滤高相似题干。 | 22 |
| `QuestionTitleIndex.__init__(self, titles=())` | 缓存现有题干的比较特征，避免逐题重复分析。 | 34 |
| `QuestionTitleIndex.add(self, title)` | 让本批后续题目也和刚通过的题干比较。 | 38 |
| `QuestionTitleIndex.contains(self, title)` | 匹配同条件下的相同或高度相似题干。 | 42 |

## app/resources.py

| 函数及参数 | 用途 | 源码行 |
| --- | --- | --- |
| `workspace_search(user: CurrentUser, db: DB, q: Annotated[str, Query(min_length=1, max_length=100, description='搜索课程名称或简介、资料文件名与知识点名称。')], limit: Limit=20, offset: Offset=0)` | 在账号自己的课程、资料与知识点中按关键词分页搜索。 | 29 |
| `courses(user: CurrentUser, db: DB, q: Search='', status: CourseStatus='all', limit: Limit=50, offset: Offset=0)` | 按关键词和归档状态查询本人课程，返回资料数量、分页结果和课程页签计数。 | 72 |
| `create_course(body: CourseCreate, user: CurrentUser, db: DB)` | 创建属于当前账号的课程；ID 和时间由服务端生成，初始已完成课时为 0。 | 103 |
| `course_detail(course_id: CourseId, user: CurrentUser, db: DB)` | 返回本人课程的名称、简介、课时与进度，可用于动态显示知识星图课程标题。 | 125 |
| `update_course(course_id: CourseId, body: CoursePatch, user: CurrentUser, db: DB)` | 部分更新课程；已完成课时不能超过总课时，progress 由后端计算，不接受前端伪造百分比。 | 143 |
| `delete_course(course_id: CourseId, user: CurrentUser, db: DB)` | 删除本人课程及由该课错题生成的任务；外键级联删除资料、题库、作答、图谱和问答，返回 204。 | 170 |
| `materials(user: CurrentUser, db: DB, courseId: OptionalCourse=None, q: Search='', limit: Limit=50, offset: Offset=0)` | 查询本人资料元信息，可按课程和文件名过滤；列表不加载原文件和大段正文。 | 195 |
| `upload_material(course_id: CourseId, request: Request, user: CurrentUser, db: DB, file: Annotated[UploadFile, File(description='课程原始资料文件，multipart/form-data 字段名必须为 file；TXT/MD ≤500 KB，PDF ≤20 MB。')])` | 通过 multipart/form-data 的 file 字段上传 TXT/MD/PDF。文本上限 500 KB，PDF 20 MB/200 页；原文件和解析正文持久保存在 MySQL。扫描 PDF 不做 OCR。 | 224 |
| `material_detail(material_id: MaterialId, user: CurrentUser, db: DB)` | 返回资料元信息和解析后的 text，用于阅读、检索和引用定位；原文件使用单独下载接口。 | 265 |
| `material_file(material_id: MaterialId, user: CurrentUser, db: DB, inline: InlinePreview=False)` | 返回原始二进制文件。请求需要 Bearer；前端可先 fetch 得到 Blob，再创建 iframe 预览地址。 | 284 |
| `delete_material(material_id: MaterialId, user: CurrentUser, db: DB)` | 删除本人资料，已有问答和判题保留历史快照，但之后跳转到被删来源会返回 404。 | 305 |
| `tasks(user: CurrentUser, db: DB, status: TaskStatus='all', limit: Limit=50, offset: Offset=0)` | 按任务状态查询本人复习计划；today 按 Asia/Shanghai 日期匹配。 | 327 |
| `create_task(body: TaskCreate, user: CurrentUser, db: DB)` | 保存父任务与未完成小任务清单，或关联习题；服务端生成 ID。 | 353 |
| `task_detail(task_id: TaskId, user: CurrentUser, db: DB)` | 返回有序小任务或习题进度；历史作答不会计入新习题计划。 | 371 |
| `update_task(task_id: TaskId, body: TaskPatch, user: CurrentUser, db: DB)` | 原子编辑本人任务与清单；已有小任务保留数据库勾选状态，父任务自动聚合。 | 390 |
| `toggle_subtask(task_id: TaskId, subtask_id: SubtaskId, body: SubtaskToggle, user: CurrentUser, db: DB)` | 锁定本人父任务后勾选子项；全部完成才发完成提醒，取消任一项恢复待办。 | 425 |
| `delete_task(task_id: TaskId, user: CurrentUser, db: DB)` | 删除当前账号的指定任务，成功返回 204 无正文。 | 453 |

## app/review_coach.py

| 函数及参数 | 用途 | 源码行 |
| --- | --- | --- |
| `recent_weak_points(db, user_id, course_id)` | 只按近 14 天每题最后一次作答排名，优先仍错题数最多的知识点。 | 72 |
| `choose_focus(settings, body, points)` | 以近期表现为工具输入，让模型选择下一步；仅接受范围内的知识点索引。 | 93 |
| `unseen_questions(db, user_id, course_id, node_id, limit)` | 取同知识点未做过且仍在题库内的题目，过滤换说法的重复题。 | 135 |
| `review_preview(db, user_id, body, settings)` | 按薄弱点、资料证据和未做题提供预览；查询阶段不创建任务。 | 155 |
| `confirm_review(db, user_id, body)` | 验证课程、知识点与选题并保存为今日习题计划；相同设置的重试返回原计划。 | 181 |

## app/review_evidence.py

| 函数及参数 | 用途 | 源码行 |
| --- | --- | --- |
| `variant_candidates(db, user_id, course_id, node_id, *, lock=False)` | 按创建顺序读取本知识点仍在题库且未作答的候选题。 | 11 |
| `evidence_cards(db, node, rows)` | Use attempt snapshots for historical answers and current rows for actionable resources. | 22 |
| `card_source(snapshot, materials)` | Only link to current materials and use the original citation from the latest wrong snapshot. | 63 |
| `card_retests(db, node, wrong_by_question)` | Keep an existing actionable plan, then resolve newer submissions through their durable retestOf snapshot. | 75 |

## app/review_intervention.py

| 函数及参数 | 用途 | 源码行 |
| --- | --- | --- |
| `prerequisite_paths(db, attempt, nodes)` | 从当前点沿 source → target 的反方向搜索，循环边与重复路径只访问一次。 | 16 |
| `recent_practice(db, attempt, ancestors)` | 在 14 天内，每个前置节点的每道题只用最近一次作答作为证据。 | 37 |
| `intervention_plan(db, attempt, target, label, reason)` | 同一课程和起终点仅保留一条自动待办，复用原复习计划入口。 | 53 |
| `diagnose_wrong_attempt(db, attempt)` | 选中有足够历史错题证据的最近前置点，证据不足时保守复习当前点。 | 84 |

## app/review_materials.py

| 函数及参数 | 用途 | 源码行 |
| --- | --- | --- |
| `ready_materials(db, user_id, course_id, material_id=None)` | 读取课程范围内可检索的资料正文，按需限定一份资料。 | 7 |

## app/schemas.py

| 函数及参数 | 用途 | 源码行 |
| --- | --- | --- |
| `Credentials.email_valid(cls, value)` | 验证邮箱格式并转为小写，统一登录账号查询规则。 | 33 |
| `EmailCodeRequest.email_valid(cls, value)` | 复用账号邮箱格式校验，保证发信与注册使用相同规范化规则。 | 69 |
| `Patch.reject_null(self)` | PATCH 请求拒绝 null 和空对象；需要保持原值时应省略该字段。 | 90 |
| `ProfilePatch.avatar_valid(cls, value)` | 限制头像为应用上传流程生成的 JPEG Data URL。 | 194 |
| `ProfilePatch.contact_email_valid(cls, value)` | 验证联系邮箱，允许空字符串表示暂未设置。 | 210 |
| `TaskFields.reminder_valid(cls, value)` | 要求明确时区，并归一为数据库使用的 UTC。 | 220 |
| `TaskFields.date_valid(cls, value)` | 校验日期为规范 YYYY-MM-DD，允许空字符串表示未指定日期。 | 230 |
| `TaskFields.target_valid(cls, value)` | 限制任务跳转目标为允许的站内 /app/ 路径，拒绝外部 URL。 | 243 |
| `TaskCreate.validate_subtasks(self)` | Reject explicit null and exercise checklists, and forbid completion bypass. | 269 |
| `TaskPatch.reject_null(self)` | 允许显式清空提醒时间，其余必需字段不接受 null。 | 309 |
| `QuestionCreate.answer_exists(self)` | 检查正确答案下标在选项范围内，并拒绝重复选项。 | 428 |
| `EdgeCreate.no_self_edge(self)` | 拒绝知识点节点与自身相连。 | 467 |

## app/security.py

| 函数及参数 | 用途 | 源码行 |
| --- | --- | --- |
| `hash_password(password)` | 使用随机盐和 PBKDF2-SHA256 生成密码哈希，禁止存储明文密码。 | 14 |
| `check_password(password, encoded)` | 按保存的盐与迭代次数计算密码摘要，并以恒定时间比较结果。 | 21 |
| `token_digest(token)` | 将客户端随机令牌转换为 SHA-256 摘要，数据库只保存摘要。 | 30 |
| `RateLimiter.__init__(self)` | 初始化单进程频率窗口和线程锁；多实例部署时应改为共享限流。 | 37 |
| `RateLimiter.check(self, key, limit, window=60)` | 按 key 在滚动时间窗中计数，超过 limit 时抛出带 Retry-After 的 429。 | 42 |

## app/seed.py

| 函数及参数 | 用途 | 源码行 |
| --- | --- | --- |
| `seed_user(db, user_id)` | 为指定账号导入显式样例课程、资料、题库、任务和图谱，不伪造作答或完成进度。 | 10 |

## app/serializers.py

| 函数及参数 | 用途 | 源码行 |
| --- | --- | --- |
| `iso(value)` | 将数据库 UTC 时间转为以 Z 结尾的 ISO 8601 字符串。 | 7 |
| `profile(user)` | 将用户展示资料转换为 Vue 使用的 camelCase 字段，不返回密码。 | 12 |
| `user_view(user)` | 构造登录身份响应；体验账号隐藏内部生成的登录邮箱。 | 19 |
| `course_view(row)` | 将课程 ORM 转为响应字段，并按完成课时计算进度百分比。 | 26 |
| `material_view(row, detail=False)` | 构造资料元信息；detail=true 才附带解析正文，不返回原始二进制。 | 35 |
| `question_view(row, graded=False)` | 构造题目结构；仅 graded=true 时加入答案和解析，供判题快照使用。 | 46 |
| `attempt_view(row)` | 序列化作答记录，包含判题结果、幂等键和服务端时间。 | 56 |
| `task_view(row)` | 序列化复习任务，将未指定计划日期转换为空字符串。 | 66 |
| `coach_history_view(row)` | 读取已保存的历史建议以及生成时的课程名称、目标和时间。 | 79 |
| `chat_view(row)` | 序列化持久化问答和来源快照，标明真实使用的模型/检索模式。 | 85 |

## app/services.py

| 函数及参数 | 用途 | 源码行 |
| --- | --- | --- |
| `parse_material(filename, content)` | 验证文件类型和大小，解析 TXT/MD/PDF，返回正文、类型、MIME 和解析状态；不做 OCR。 | 53 |
| `pdf_page_number(text_prefix)` | 根据 PDF 解析正文中的分页标记，返回引文起点所在页。 | 99 |
| `make_source(material, excerpt, first, score)` | 从原文字串构造可点击的引用，偏移按浏览器使用的 UTF-16 字符单位保存。 | 109 |
| `study_overview_sources(materials)` | 选取不同位置的真实资料片段，为未指定知识点的梳理或出题提供上下文。 | 118 |
| `study_topic(question)` | 从学习指令中分离检索主题；空主题表示对资料整体提出的请求。 | 149 |
| `retrieve(question, materials, *, practice=False)` | 轻量词项检索，不宣称向量检索；引用始终由本用户实际资料片段生成。 | 155 |
| `answer_question(settings, question, materials)` | 按主题检索或选取代表片段，基于课程资料回答、出题及拓展。 | 206 |
| `source_context(sources)` | 将原文片段排为从 1 开始的模型引用清单。 | 238 |
| `model_completion(settings, operation, messages, *, max_tokens, tools=None, timeout_seconds=None, vision=False)` | 统一模型请求、大小限制、错误处理和无正文的调用指标。 | 244 |

## app/study.py

| 函数及参数 | 用途 | 源码行 |
| --- | --- | --- |
| `today_local()` | 返回 Asia/Shanghai 对应的当天日期，供任务与报告统计使用。 | 29 |
| `percent(correct, count)` | 计算与 JavaScript Math.round 一致的整数百分比，分母为 0 时返回 0。 | 34 |
| `questions(user: CurrentUser, db: DB, courseId: RequiredCourse, limit: Limit=50, offset: Offset=0, knowledgeNodeId: OptionalKnowledgeNode=None, taskId: OptionalQuestionTask=None)` | 读取当前课程题库或指定习题计划的题目。保留既有计划里的题目，答案只在判题后返回。 | 52 |
| `question_detail(question_id: QuestionId, user: CurrentUser, db: DB)` | 查询单道题的题面。已移出题库的题目仅供已有作答者回看。 | 86 |
| `has_question_attempt(db, question)` | 检查本人是否有这道题的作答历史。 | 94 |
| `create_question(course_id: CourseId, body: QuestionCreate, user: CurrentUser, db: DB)` | 手工创建本人课程题目，来源必须属于同一课程。查重时统一全半角 ASCII 字符，同题干、同选项返回 409。 | 115 |
| `locked_question(db, user_id, question_id)` | 串行化题目删除、关联变更、作答与复测任务创建。 | 129 |
| `delete_question(course_id: CourseId, question_id: QuestionId, user: CurrentUser, db: DB)` | 从本人指定课程移除一道题，保留作答、错题及原有习题计划。对同一道已移除题目重复调用仍返回 204。 | 146 |
| `link_question(course_id: CourseId, question_id: QuestionId, body: QuestionKnowledgeLink, user: CurrentUser, db: DB)` | 关联已有题目，并为此前未关联的作答补齐 ID；保留既有历史归属和题面快照。 | 159 |
| `graded_result(row)` | 从不可变题目快照构造判题响应，重试不会随之后的题库修改而改变答案。 | 176 |
| `submit(body: AttemptCreate, user: CurrentUser, db: DB)` | 按题库答案判分并保存不可变快照。相同 submissionId 和相同请求只记一次；同键不同内容返回 409。 | 197 |
| `attempts(user: CurrentUser, db: DB, courseId: OptionalCourse=None, limit: Limit=50, offset: Offset=0)` | 读取当前账号的真实作答记录，可按课程筛选，按时间倒序返回。 | 257 |
| `mistake_statement(user_id, course_id=None, node_id=None)` | 用窗口函数查询每题最近作答、最近错误和错误次数，避免按前端缓存判断错题。 | 267 |
| `mistake_statement.ranked(wrong_only=False)` | 为每题的作答按时间和记录 ID 排序，按需只保留错误记录供外层查询连接。 | 274 |
| `mistake_view(result)` | 组合错题快照和最近作答，计算 reviewed 并输出错误次数。 | 293 |
| `mistakes(user: CurrentUser, db: DB, status: MistakeStatus='all', courseId: OptionalCourse=None, limit: Limit=50, offset: Offset=0, knowledgeNodeId: OptionalKnowledgeNode=None)` | 收录历史曾答错的题；最近一次正确标记 reviewed，最近一次错误标记 pending。返回最近错误和最近作答快照。 | 314 |
| `review_evidence(course_id: CourseId, node_id: KnowledgeNodeId, user: CurrentUser, db: DB, limit: ReviewEvidenceLimit=5, offset: Offset=0)` | 按最近答错时间返回本人课程节点的错题、讲义和变式复测。已有待办仍可继续作答，历史复测结果晚于最近答错才展示。 | 335 |
| `plan_mistake(question_id: QuestionId, user: CurrentUser, db: DB)` | 为本人已答错题创建待复习任务；已有同题待办时返回原任务，不重复创建。 | 361 |
| `plan_retest(question_id: QuestionId, user: CurrentUser, db: DB, draft: QuestionCreate \| None=None)` | 为真实错题安排同节点复测。可提交已审核草稿，服务端将该题与计划一并保存。 | 369 |
| `schedule_mistake(db, user_id, question_id, *, retest, draft=None)` | 同题同类型待办去重，保留原题重做和变式复测两个入口。 | 374 |
| `unseen_variant(db, question)` | 选择同节点、题干不同且当前用户未提交过的题目。 | 410 |
| `save_retest_draft(db, origin, draft)` | 只保存与原错题同节点且有可验证讲义引用的已审核变式题。 | 422 |
| `report_points(db, conditions)` | 按课程和稳定节点统计；没有活动节点的历史记录沿用名称快照。 | 441 |
| `report_summary(db, user_id, range_value='all', course_id=None)` | 按账号、课程和范围聚合作答，计算正确率、用时、知识点和上海时区近七日统计。 | 454 |
| `report(user: CurrentUser, db: DB, range: ReportRange='all', courseId: OptionalCourse=None)` | 根据服务端作答记录计算正确率、累计用时、知识点统计和最近七天柱图。空账号返回零或空数组，不制造成绩。 | 490 |
| `overview(user: CurrentUser, db: DB)` | 聚合当前账号的课程数、资料数、作答次数、正确率和待复习任务；适合总览页一次读取。 | 518 |
| `overview.count(model, *extra)` | 统计当前账号某类 ORM 资源的数量，可追加额外筛选条件。 | 520 |
| `knowledge(user: CurrentUser, db: DB, courseId: RequiredCourse)` | 读取数据库中维护的节点与连线，同时返回 ID 连接 links 和下标连接 edges。nodes/edges 必须配套传给星图组件；读取不会自动生成知识点。 | 546 |
| `node_practice(db, user_id, course_id)` | 只有在最近一次错误后答对不同题的复测，才把节点标为通过复测。 | 562 |
| `touch_course_graph(course, user, db)` | 便捷节点/连线修改同步版本，防止旧整图编辑覆盖刚保存的内容。 | 581 |
| `lock_course_graph(db, user, course_id)` | 与整图保存使用相同课程行锁，串行化同一课程的图谱修改。 | 592 |
| `create_node(course_id: CourseId, body: NodeCreate, user: CurrentUser, db: DB)` | 保存节点名称、介绍和 SVG 坐标；返回节点 ID，后续创建连线使用此 ID。 | 615 |
| `create_edge(course_id: CourseId, body: EdgeCreate, user: CurrentUser, db: DB)` | 连接同一课程内的两个节点；source/target 使用节点 ID，不能自连，重复返回 409。 | 641 |

## app/study_buddies.py

| 函数及参数 | 用途 | 源码行 |
| --- | --- | --- |
| `other_id(row, user_id)` | 返回关系中的另一方。 | 91 |
| `buddy_view(row, actor, name, avatar, avatar_frame)` | 返回关系方向及昵称，双方确认后共享头像及头像框。 | 96 |
| `own_buddy(db, buddy_id, user_id, *, lock=False, accepted=False)` | 只允许参与方读取关系，聊天额外要求邀请已被接受。 | 104 |
| `current_buddies(db, user_id, *, accepted=False, include_avatar=False)` | 查询本人参与的关系和对方昵称，搭子列表可同时读取头像。 | 116 |
| `list_buddies(user: CurrentUser, db: DB)` | 读取搭子码、已确认关系和双向未处理邀请。 | 130 |
| `unread_messages(user: CurrentUser, db: DB)` | 只统计双方已确认关系中，对方发给本人的未读消息。 | 137 |
| `invite_buddy(body: BuddyInvite, request: Request, user: CurrentUser, db: DB)` | 按搭子码邀请；双方同时邀请时保留同一条待确认关系。 | 154 |
| `accept_buddy(buddy_id: BuddyId, user: CurrentUser, db: DB)` | 邀请接收方可以确认，重复确认返回已建立的关系。 | 179 |
| `remove_buddy(buddy_id: BuddyId, user: CurrentUser, db: DB)` | 参与方可取消、拒绝待处理邀请或移除关系。 | 192 |
| `message_view(row, user_id)` | 序列化纯文本消息和发送方向。 | 201 |
| `list_messages(buddy_id: BuddyId, user: CurrentUser, db: DB, before: BeforeMessage=None)` | 读取最新 40 条消息，或通过游标分页读取更早的对话。 | 209 |
| `send_message(buddy_id: BuddyId, body: MessageInput, request: Request, user: CurrentUser, db: DB)` | 向双方确认的搭子对话中添加一条纯文本消息。 | 227 |
| `read_messages(buddy_id: BuddyId, body: ReadMessages, user: CurrentUser, db: DB)` | 只标记这一对话内已看到的来信，保留读取之后新到的消息。 | 240 |
| `ranking(user: CurrentUser, db: DB, period: RankingPeriod='week')` | 按北京时间当日、本周或本月，在互相确认的搭子内计算同口径排名。 | 258 |

## app/study_feed.py

| 函数及参数 | 用途 | 源码行 |
| --- | --- | --- |
| `post_view(post, author, viewer, liked, count)` | 返回动态和作者展示信息。 | 53 |
| `visible_authors(db, user_id)` | 列出账号可见的作者，即本人及已确认的学习搭子。 | 60 |
| `feed(user: CurrentUser, db: DB, before: Annotated[str \| None, Query(pattern='^[a-f0-9]{32}$', description='查询此条动态之前的记录。')]=None)` | 以游标读取可见动态，并附上当前账号的点赞状态。 | 67 |
| `publish(body: NewPost, request: Request, user: CurrentUser, db: DB)` | 发布纯文本学习笔记或错题求助，供本人和已确认的搭子查看。 | 93 |
| `like(post_id: PostId, body: LikeInput, request: Request, user: CurrentUser, db: DB)` | 设置本人在可见搭子动态上的点赞状态，每人最多一个赞。 | 105 |
| `remove(post_id: PostId, user: CurrentUser, db: DB)` | 删除本人发布的动态及对应点赞。 | 125 |

## app/study_rewards.py

| 函数及参数 | 用途 | 源码行 |
| --- | --- | --- |
| `lock_reward_account(db, user_id)` | 按账号串行化积分、卡片与兑换，余额检查和扣减不会被并发请求拆开。 | 79 |
| `count_rewards(db, user_id, kind)` | 读取指定奖励类型已入账的次数。 | 84 |
| `grant_task_reward(db, task)` | 重新打开并完成同一任务时，沿用它首次完成时的奖励。 | 90 |
| `reward_totals(db, user_id)` | 按流水汇总当前可用积分与补签卡。 | 102 |
| `owned_frames(db, user_id)` | 从兑换流水查询账号拥有的头像框。 | 108 |
| `wallet(db, user)` | 组合余额、任务奖励进度、头像框与商城目录。 | 114 |
| `get_wallet(user: CurrentUser, db: DB)` | 返回当前账号的奖励余额和可兑换商品。 | 125 |
| `redeem(body: Redeem, user: CurrentUser, db: DB)` | 核对额度并在同一事务中记账，重复兑换请求沿用已有结果。 | 132 |
| `wear_frame(body: WearFrame, user: CurrentUser, db: DB)` | 确认拥有指定头像框后保存佩戴状态。 | 153 |
| `apply_makeup(db, user, day, today)` | 只补最近六个过去日期。重试同一次补签不重复消耗，也不奖励积分。 | 162 |
| `badges(db, user_id, learning_days, checkin_days, completed_tasks)` | 计算五种徽章的进度并记录首次达到条件的徽章。 | 182 |

## app/task_progress.py

| 函数及参数 | 用途 | 源码行 |
| --- | --- | --- |
| `locked_task(db, user_id, task_id)` | Serialize submissions, edits and due scans against the same owned task. | 13 |
| `task_target(task)` | Build the trusted practice destination, including task and course context. | 21 |
| `prepare_task(db, user_id, values)` | Validate course and question ownership before adding a new task. | 26 |
| `add_task_questions(db, task, question_ids)` | Persist selected questions without importing any prior attempt progress. | 46 |
| `attempt_counts_for_completion(attempt)` | The agreed rule: every successfully saved submission counts, including wrong answers. | 56 |
| `complete_task(db, task)` | Atomically mark completion and persist exactly one completion notification. | 61 |
| `record_task_progress(db, task, attempt)` | Count only a validated submission belonging to the locked task. | 74 |
| `locked_subtasks(db, task)` | Use current locking reads after the parent lock, avoiding stale MySQL snapshots. | 86 |
| `aggregate_subtasks(db, task)` | Complete only a nonempty fully checked list, reopening on any pending child. | 95 |
| `replace_subtasks(db, task, items)` | Validate the whole edit then replace titles/order without trusting snapshot done. | 106 |

## app/verification.py

| 函数及参数 | 用途 | 源码行 |
| --- | --- | --- |
| `code_digest(secret, email, request_id, code, *, account_id=None)` | 用独立服务端密钥生成邮箱/发送批次绑定的 HMAC，数据库泄漏时不能直接枚举六位明文。 | 22 |
| `_reserve_code(db, settings, email, *, account_id=None)` | 锁定邮箱验证码槽，原子预留发送额度和新批次。 | 30 |
| `_send_email(settings, email, code, sender)` | 执行邮件适配器调用，并隐藏 SMTP 错误细节。 | 69 |
| `_activate_code(db, model, email, generation)` | 仅激活与当前预留批次匹配的验证码。 | 80 |
| `code_response(message)` | 返回与后端校验一致的有效期和重发间隔。 | 88 |
| `send_code(db, settings, email, sender)` | 预留发送额度，释放事务后发信，SMTP 成功后才激活注册码。 | 93 |
| `reset_account(email)` | 只有验证过登录邮箱的正式账号可以找回密码。 | 106 |
| `reserve_reset_code(db, settings, email)` | 对所有邮箱使用相同发送额度，只有符合条件的账号进入发信任务。 | 111 |
| `deliver_reset_code(database, settings, email, sender, generation, code)` | 在响应发出后发送邮件，成功才用独立事务激活这一批次。 | 120 |
| `consume_code(db, settings, email, code, *, account_id=None)` | 锁定验证码。失败计数单独提交，成功消费和账号更新在同一事务。 | 133 |

## app/workspace_guide.py

| 函数及参数 | 用途 | 源码行 |
| --- | --- | --- |
| `read_tool(name, description, properties=None)` | 声明一个只读工具；课程与账号始终由服务端绑定。 | 42 |
| `manual_topic(question, page)` | 当模型不可用时，将常见操作问题映射到手册入口。 | 61 |
| `select_tools(settings, body)` | 让模型选择本次查询，严格验证名称和参数，失败时交给手册。 | 77 |
| `material_status(db, user_id, course_id)` | 统计已经上传的资料与可用于检索的资料。 | 117 |
| `practice_status(db, user_id, course_id)` | 统计知识点、可用题目与有效关联，跳过已从题库移除的题目。 | 124 |
| `guide_answer(db, user_id, body, settings)` | 验证权限，执行选中的只读工具并组合真实状态与手册提示。 | 137 |

## scripts/admin_demo.py

| 函数及参数 | 用途 | 源码行 |
| --- | --- | --- |
| `demo_database(path)` | 每次预览创建临时数据库，启用与业务库一致的外键检查。 | 24 |
| `demo_database.enable_foreign_keys(connection, _)` | 让本地预览执行关联完整性检查。 | 29 |
| `seed_preview(database, username, password)` | 创建管理员和带有固定示例内容的虚构学习账号。 | 42 |
| `main()` | 从回环地址启动独立预览，结束时清理临时数据。 | 54 |

## scripts/check_database.py

| 函数及参数 | 用途 | 源码行 |
| --- | --- | --- |
| `main()` | 只读检查 MySQL 连接、版本、数据包和迁移，成功返回 0，配置/连接错误返回 1。 | 13 |

## scripts/create_admin.py

| 函数及参数 | 用途 | 源码行 |
| --- | --- | --- |
| `main()` | 从隐藏提示或进程环境读入密码并创建账号。 | 14 |

## scripts/export_docs.py

| 函数及参数 | 用途 | 源码行 |
| --- | --- | --- |
| `cell(value)` | 转义 Markdown 表格中的分隔符与换行，不改变参数实际含义。 | 18 |
| `render_type(value)` | 将 OpenAPI 字段类型压缩为人可读的类型说明。 | 23 |
| `function_docs()` | 收集 app 和诊断脚本中所有函数的签名、源码行与用途，避免遗漏。 | 36 |
| `function_docs.visit(node, prefix='')` | 递归保留类方法与嵌套函数的限定名称。 | 46 |
| `export()` | 不连接数据库，依据路由、模型及函数注释导出独立文档。 | 70 |

共 295 个函数/方法（含内部辅助函数及文档生成脚本）。
