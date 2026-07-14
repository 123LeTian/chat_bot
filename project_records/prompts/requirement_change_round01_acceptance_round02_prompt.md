# 第一次需求变更后第一次完整检验 Prompt

## User Request

第一次需求变更 `REQ-001`
已完成实现、首次验收和人工检验后 debug。现在进行需求变更后的第一次完整检验：必须以《需求说明文档》和《需求变更与扩展登记》为唯一需求依据，不得只检查功能表。逐条覆盖项目定位、技术栈与版本、架构和异步约束、A1-H5、存储设计、五类数据实体、目录与交付结构、配置和安全、教学与 Git 要求，以及 REQ-001 的全部描述和六项验收标准。验证实现、测试、文档、真实运行证据与 Git 记录一致。只处理本轮检验发现的真实缺口，不新增需求，不提前开展下一项需求变更。

## 开始前必须恢复上下文

完整读取并以以下文件为准：

- `docs/需求说明文档.md`
- `docs/需求变更与扩展登记.md`
- `docs/architecture.md`
- `docs/implementation_plan.md`
- `docs/requirements_traceability_matrix.md`
- `docs/future_extensions.md`
- `README.md`
- `src/main.py`
- `src/core/config_manager.py`
- `src/core/chat_engine.py`
- `src/core/user_manager.py`
- `src/core/session_manager.py`
- `src/core/preset_manager.py`
- `src/core/model_manager.py`
- `src/core/model_compare.py`
- `src/storage/base.py`
- `src/storage/factory.py`
- `src/storage/sqlite_backend.py`
- `src/storage/mysql_backend.py`
- `src/storage/file_backend.py`
- `src/interface/` 下全部协议文件
- `src/ui/tui/` 下全部实现文件
- `config.yaml`、`config.dev.yaml`、`config.test.yaml`、`config.prod.yaml`
- `.env.example`、`.env.dev.example`、`.env.test.example`、`.env.prod.example`
- `config/logging.yaml`、`config/presets.yaml`
- `tests/` 下全部测试文件
- `scripts/verify_multi_environment.py`
- `project_records/git_history/requirement_change_round01_multi_environment_git_history.md`

执行并记录真实 Git 基线：

```text
git status --short --branch
git branch --show-current
git rev-parse HEAD
git log -8 --oneline --decorate
git tag --list
git check-ignore .env .env.dev .env.test .env.prod
git ls-files ".env*"
```

编写本 Prompt 时观察到的基线：

- 当前分支：`master`
- 当前 HEAD：`98bf614b5a42a2ec495fe43641c026f550635622`
- REQ-001 主提交：`0c031060b0e106f29cc430d635480762b1c396af`
- REQ-001 tag：`requirement-change-round01-multi-env-v1`
- 人工检验后 debug 提交：`fa88397df586e1555ce1de9574747bf551a346b7`
- debug Git history 提交：`98bf614b5a42a2ec495fe43641c026f550635622`
- 已有用户改动：`uv.lock`（包索引镜像源重写）
- 已有未跟踪文件：`project_records/review_reports/acceptance_round02_external_integration_report.md`
- Docker Desktop 位于 `D:\tools\Docker`；专用容器 `requirement-change-round01-mysql`
  使用 `mysql:8.4`，编写时处于运行状态

执行时必须重新核对。不得还原、格式化、覆盖、删除或误提交上述用户既有改动。旧外部集成报告不是本轮报告，不得覆盖或冒充本轮证据。

## 安全边界

1. 不读取、打印、记录、复制或提交 `.env`、`.env.dev`、`.env.test`、`.env.prod`
   的完整内容。
2. 不输出 API Key、数据库密码、Authorization
   header、连接字符串、真实 token 或供应商秘密；只报告“已配置/未配置”和脱敏状态。
3. 不提交任何真实环境文件、`data/`、`logs/`、数据库文件、导出文件、缓存或容器数据。
4. 默认测试必须固定在 test/mock/临时资源，不得调用真实 LLM API，不得连接生产数据库。
5. prod 验证只允许使用本轮专用隔离 MySQL；不得连接或写入真实生产库。
6. prod 的 LLM 部分使用受控 mock 即满足登记中的“正式模型或模拟”，不要产生真实计费。
7. MySQL 测试数据统一使用 `requirement_change_round02_` 前缀，并在 `finally`
   中精确清理；不得删除其他数据。
8. 日志、异常、测试输出和项目记录中不得出现秘密原文。
9. 不引入 Web、OCR、语音识别或大型 Agent 框架；H1/H3/H4/H5 只验证预留边界，H2 只验证既定 mock/stub。
10. 不重新 `git init`，不移动或删除已有 tag，不重做 Step 0-Step
    9，不进入下一项需求变更。

## 检验原则

- 证据优先：每个“通过”必须对应代码、自动化测试、真实运行或人工操作证据。
- 不以文件名、注释、接口存在或配置解析成功代替行为验证。
- 不把 mock SQLite 冒充 prod MySQL，不把普通 list 拼接冒充 LangChain
  Memory，不把一次性完整字符串冒充逐 token 流式输出。
- H1/H3/H4/H5 的正确结果是接口已预留、未越界实现；不得因其没有完整产品功能而误报缺陷。
- H2 的正确结果是 mock/stub 并行对比已实现且失败隔离；不得声称默认支持真实多模型并发。
- 先审查、再复现、再最小修复；不得进行无关重构或依赖升级。
- 若发现缺口，先在报告中记录需求编号、证据、严重级别和最小修复策略，再修改。
- 同一缺陷最多修复两次；仍失败则停止完成提交和 tag，保留现场并报告人工介入点。
- 必须建立全文需求清单，不得用“A-H 已覆盖”代替技术栈、存储设计、数据实体、目录、教学和版本控制要求。
- 《需求说明文档》中的每个表格行、编号项和明确约束，以及《需求变更与扩展登记》中的每条描述、实现步骤和验收复选框，都必须有独立状态；禁止合并后遗漏。
- 状态只允许：`通过`、`失败`、`阻塞`、`待人工确认`、`不适用（附文档依据）`。不得使用含糊的“基本通过”。

## 第一阶段：静态需求追踪审查

逐项建立“需求 -> 实现 -> 测试 -> 运行证据 -> 结论”表，至少覆盖：

### 0. 项目、技术栈与工程约束

#### 项目定位与运行方式

- 项目仍是教学型 LangChain 多轮会话系统，当前交互实现为 TUI；WebUI 只能保留统一接口，不得出现未登记的完整 Web 实现。
- Python 最低版本必须是 3.10；代码不得依赖仅在 3.11/3.12 可用且没有兼容处理的语法或标准库行为。
- 环境管理使用 uv；安装、运行、测试和锁文件流程可复现。
- 全链路设计保持
  `asyncio`：LLM、存储、文件 IO、日志和用户输入不得在事件循环中执行已知阻塞操作。
- 架构保持业务层、数据模型层、存储层、接口定义层和 UI 实现层的单向依赖；core 不依赖 TUI，TUI 不直接依赖具体存储后端。

#### 依赖和版本

逐一核对 `pyproject.toml`、`requirements.txt`、`uv.lock` 和实际环境：

- `langchain==1.3.11`
- `langchain-core==1.4.8`
- `langchain-openai==1.3.2`
- `aiosqlite`、`aiomysql`
- `rich`、`prompt_toolkit`
- `pydantic`、`pydantic-settings`、`python-dotenv`、`pyyaml`
- `pytest`、`pytest-asyncio`、`ruff`
- MySQL 8 认证所需的既有安全依赖可保留，但必须说明依据。
- 不得存在未登记的 Web、OCR、图像识别、语音识别或大型 Agent 框架。
- `uv lock --check` 必须通过；不得为了检验而重写或提交当前用户已有的 `uv.lock`
  镜像源差异。

#### Python 兼容性

- 至少在 Python 3.10 和当前项目默认 Python 上执行核心测试；记录解释器完整版本和退出码。
- 若本机没有 Python 3.10，可由 uv 使用隔离解释器运行；不得修改项目最低版本来规避失败。
- Python 3.10 验证至少覆盖配置、模型/Schema、三种存储契约、ChatEngine 和集成流程。

#### 目录与交付结构

- 核对需求文档列出的所有必需路径均存在：根配置、`config/`、`src/core`、`src/models`、`src/storage`、`src/interface`、`src/ui/tui`、`src/ui/web`、`tests`、`scripts`、`docs`、README、pyproject、requirements 和 gitignore。
- 允许后续阶段增加已登记模块，但不得缺失原要求模块或让新增目录破坏分层边界。
- `.env*` 真实文件、`data/`、`logs/`、数据库、导出和缓存必须位于忽略边界内。

#### 教学与可维护性

- 本轮报告和 session log 必须使用完整 3W1H：What、Why、Who、How。
- 检查复杂异步、事务、Memory、配置优先级和安全边界是否有必要且准确的中文说明；不得要求为所有显然代码机械补注释。
- README 必须让新使用者能够安装、选择环境、初始化数据源、启动 TUI、运行 smoke/pytest，并理解 mock 与真实外部服务边界。

### 存储架构与数据模型

#### 三种存储后端

- `StorageBackend` 必须定义统一异步契约，SQLite、MySQL、File 三个后端实现同一组行为。
- `StorageFactory` 必须按配置选择 `sqlite|mysql|file`，拒绝空值和非法类型，不静默回退。
- 对三个后端运行同一套契约测试：用户、预设、会话、消息、搜索、token、用户配置 CRUD，以及更新模型/预设等当前正式接口。
- SQLite 使用 `aiosqlite` 和独立文件；MySQL 使用 `aiomysql`
  和参数化 SQL；FileBackend 的文件读取、写入和原子持久化不得阻塞事件循环。
- 三个后端的错误语义、排序、唯一性、级联删除和返回 Pydantic 模型应一致；差异必须有需求依据和测试。

#### 五类数据实体与关系

逐字段核对 Pydantic Schema、SQLite DDL、MySQL DDL、File 序列化和测试：

- User：`id`、`username`
  唯一、`default_model`、`default_preset_id`、`created_at`、`updated_at`。
- Session：`id`、`user_id`、`title`、`model_name`、`preset_id`、prompt/completion
  token 累计、时间字段。
- Message：`id`、`session_id`、`role`、`content`、prompt/completion
  token、`created_at`。
- Preset：`id`、可空
  `user_id`、`name`、`description`、`system_prompt`、`is_builtin`、时间字段。
- UserConfig：`id`、`user_id`、`key`、`value`、`updated_at`，同一用户 key 唯一。
- 关系必须满足 User 1:N Session、Session 1:N Message、User 1:N 私有 Preset、Preset 1:N
  Session（可空）、User 1:N UserConfig。
- 删除用户必须清理其会话、消息、私有预设和配置；删除会话必须清理消息；删除预设后会话引用必须按既定契约安全处理。
- datetime 必须保持 UTC/时区语义，SQLite/MySQL/File 往返后不丢失关键字段。

### A. 核心对话 A1-A5

- A1：确认使用 LangChain `BaseChatMessageHistory` 或等价正式 Memory 机制维持多轮上下文。
- A2：确认真实调用链使用 `astream`，TUI 能逐 chunk 渲染，不是完成后一次输出。
- A3：检查 LLM、存储、日志、文件导出和 TUI 输入的异步边界；阻塞文件 IO 必须离开事件循环。
- A4：确认 OpenAI-compatible base URL、key、model 可配置；秘密只来自当前环境或进程注入。
- A5：确认会话内模型切换保留历史，成功后持久化；失败时内存和存储状态不分裂。

### B. 用户管理 B1-B4

- 创建、唯一性、切换、删除二次确认。
- 删除用户时关联会话、消息、私有预设和配置级联清理。
- 使用两个用户实际证明会话、消息、搜索、预设、导出和默认配置互不可见。

### C. 会话管理 C1-C7

- 新建、加载、列表、重命名、删除确认和唯一 session ID。
- 用户消息在 LLM 前持久化，AI 消息在流完成后保存；失败时用户消息不得丢失。
- 首条用户消息自动生成不超过 30 字符的标题。
- 加载历史会话继续对话时，模型、预设、Memory 和 token 累计状态一致。

### D. 预设 D1-D4

- 内置预设完整、共享且只读；至少覆盖翻译助手、代码专家、创意写手和英语老师。
- 自定义预设 CRUD、用户隔离和删除/切换回退正确。
- 新建会话可选择预设或明确选择“不使用预设”。
- TUI 预设管理菜单可到达并提供完整操作。

### E. 搜索与统计 E1-E2

- 搜索范围严格限制当前用户，展示匹配消息及所属会话。
- 真实模型 usage 元数据存在时优先使用；内置 mock 明确为 0/0；轮次和会话累计持久化一致。

### F. 导出 F1-F2

- Markdown 包含会话元数据和完整消息，内容、角色、顺序正确。
- 路径严格位于
  `data/users/{username}/exports/`，文件名包含安全标题和日期，不允许路径穿越。

### G. 基础设施 G1-G3

- G1：超时、最大重试、最终失败、成功重试和取消行为均有受控测试。
- G2：JSON
  Lines 结构化日志完整、并发写入安全、关闭时 flush、写入失败可传播、敏感字段递归脱敏。
- G3：完整 Pydantic 配置树验证，日志配置独立，配置优先级和秘密边界符合 REQ-001。

### H. 后期接口 H1-H5

- H1：统一 UI Protocol 可导入，TUI 依赖业务接口，WebUI 没有越界实现或引入框架。
- H2：请求/结果模型、`ModelCompareService`、async compare、`asyncio.gather`
  或等价并发、单模型失败隔离、mock 默认零真实 API。
- H3：多模态 DTO/Protocol 和明确 NotImplemented stub；无 OCR/识图依赖。
- H4：STT/TTS DTO/Protocol 和明确 NotImplemented stub；无语音依赖。
- H5：Tool
  Protocol/Registry/请求结果模型；只允许安全注册和列出，不注册 shell、删除、敏感文件读取等危险工具。
- 对需求文档“H2 基础功能完成后必须实现”的表述做准确判定：当前可接受交付是已经可运行、可并发、可失败隔离的 mock/stub 服务；若文档或 README 声称真实多模型 API 已完成，应判为文档缺陷。

### REQ-001 多环境隔离

- `APP_ENV` 缺失时为 dev；只接受精确的
  `dev|test|prod`；空白、大小写错误和非法值立即失败。
- 加载顺序必须为：代码安全默认值 < `config.yaml` < `config.{APP_ENV}.yaml` <
  `.env.{APP_ENV}` < 进程环境变量。
- YAML 深度合并必须保留未覆盖的同级嵌套字段；最终完整树必须经过 Pydantic 校验。
- 不默认读取通用 `.env`；显式 `env_path` 仅可用于受控测试且不能绕过环境合法性。
- dev/test/prod 的 YAML、dotenv 模板、模型配置和数据源必须彼此独立。
- prod 缺少任一 MySQL 必需参数时必须受控失败，异常不得包含连接信息或秘密。
- 默认 pytest 必须固定使用 test/mock/临时资源，不受宿主 `APP_ENV` 或真实 dotenv 污染。

## 第二阶段：自动化验证

按顺序执行并保存命令、退出码、通过/失败/跳过数量和脱敏摘要：

```text
uv run python -m src.main --smoke
uv lock --check
uv run python --version
uv run --frozen --python 3.10 python --version
uv run --frozen --python 3.10 pytest -q tests/test_schemas.py tests/test_storage_contract.py tests/test_chat_engine.py tests/test_config_logging.py tests/test_integration_flow.py
uv run pytest -q tests/test_config_logging.py
uv run pytest -q tests/test_integration_flow.py
uv run pytest -q tests/test_model_manager.py
uv run pytest -q tests/test_chat_engine.py
uv run pytest -q tests/test_user_manager.py tests/test_session_manager.py tests/test_preset_manager.py
uv run pytest -q tests/test_future_interfaces.py tests/test_model_compare_stub.py
uv run pytest -q tests/test_tui_logic.py
uv run pytest -q tests/test_storage_contract.py tests/test_storage.py
uv run ruff check .
uv run pytest -q
git diff --check
```

必须额外验证：

1. 在宿主进程预设错误/生产 `APP_ENV` 时，默认 pytest 仍只使用 test/mock/临时资源。
2. 使用三个虚构秘密哨兵证明 `.env.dev/.env.test/.env.prod`
   不串读，且进程环境拥有最高优先级；输出不得包含哨兵原文。
3. 对非法、空白和大小写错误的 `APP_ENV` 做参数化失败测试。
4. 检查日志和异常文本不包含 API Key、MySQL 密码、完整连接串或 dotenv 内容。
5. 检查 TUI 不直接实例化 SQLite/MySQL/File 后端，业务层不依赖 TUI。
6. 检查 `pyproject.toml` 中没有超出需求边界的新框架依赖。
7. 用共享契约分别验证 SQLite、File 和隔离 MySQL；MySQL 契约不得用 SQLite/mock 替代。
8. 对 SQLite/MySQL/File 做实体字段往返、排序、唯一性、关联更新和级联删除验证。
9. 验证 FileBackend 的业务路径文件 IO 离开事件循环线程，且写入采用既有原子策略。
10. 核对 `pyproject.toml`、`requirements.txt`、`uv.lock`
    的直接依赖集合和固定版本无矛盾；镜像 URL 差异不等于版本差异。

## 第三阶段：真实三环境验收

### dev

- `APP_ENV=dev`，确认选中 dev YAML、dev dotenv 路径、dev SQLite 和低成本/mock 模型。
- 使用 `requirement_change_round02_dev_`
  唯一标识完成：创建用户 -> 选择/创建预设 -> 新建会话 -> 两轮对话 -> 会话内模型切换 -> 搜索 -> 重命名 -> 导出。
- 验证标题生成、Memory、消息持久化、token 统计、结构化日志和导出路径。

### test

- `APP_ENV=test`，确认独立 test SQLite，运行全量 pytest，零真实 API 调用。
- 使用 `requirement_change_round02_test_` 唯一标识做最小 CRUD，证明与 dev 数据互不可见。

### prod

- 优先复用专用容器 `requirement-change-round01-mysql`；执行前确认镜像为
  `mysql:8.4`、容器运行且数据库是隔离测试用途。
- Docker CLI 路径可使用
  `D:\tools\Docker\resources\bin\docker.exe`，不得修改全局安全或代理设置。
- `APP_ENV=prod`，由 `ConfigManager` 加载被忽略的 `.env.prod`；不得读取或打印文件内容。
- 使用真实 MySQL 和受控 mock
  LLM 完成：创建用户 -> 预设 -> 新建会话 -> 两轮对话 -> 搜索 -> 导出。
- 使用独立连接查询确认业务记录实际写入专用数据库；执行显式事务 rollback 并确认回滚记录为零。
- dev/test 流程执行前后，查询 prod，确认对应 dev/test 标识始终为零。

### 交叉隔离与清理

- 同时保留三个环境的唯一标识，分别从三个后端查询；每个环境只能看到自己的标识。
- 在 `finally`
  中按精确 ID 删除本轮用户，依靠外键级联清理会话、消息、预设和配置；删除本轮导出目录。
- 查询 prod MySQL，确认 `requirement_change_round02_`
  前缀在 users、sessions、messages、presets、user_configs 中均为零残留。
- 不删除 `requirement_change_round01_` 之外的历史/其他用户数据，不删除容器或其他容器。

## 第四阶段：TUI 第二次人工检验

自动化代理必须先完成可自动验证部分，再给出一份编号清晰的人工操作清单。只有用户实际反馈结果后，才能把对应人工项目标为通过。至少检查：

1. 启动、主菜单、退出和返回路径无阻塞、无重叠、无重复提示。
2. 创建/切换/删除用户及确认提示。
3. 新建/加载/重命名/删除会话；空列表、长列表、非法序号和取消操作。
4. 内置/自定义预设选择与管理，“不使用预设”路径。
5. 两轮对话的 thinking、逐 token 输出、模型/预设标签、标题和 token 展示。
6. 会话中模型切换成功、失败回滚及重启后恢复。
7. 搜索、单个导出、批量导出及文件内容。
8. 中英文序号、空输入、超长输入、Ctrl+C/EOF 和异常恢复。
9. dev/test/prod 当前环境名称只显示环境名，不显示任何秘密。

不得把自动化测试结果冒充用户人工操作结果；若用户尚未执行，报告状态必须写“待人工确认”。

## 缺陷处理与严重级别

- P1：秘密泄露、生产库风险、跨用户/跨环境数据泄露、数据破坏、核心流程不可用。
- P2：需求主流程错误、持久化不一致、Memory/流式/异步契约不成立、验收声明与真实行为冲突。
- P3：非核心交互、文案、轻微布局或可恢复边界问题。

发现 P1/P2 时必须先修复并增加回归测试，重新执行受影响专项和全量质量门禁。存在未说明的 P1/P2、prod 未真实使用隔离 MySQL、清理非零或人工必验项失败时，不得创建完成提交或 tag。

## 必须创建或更新的本轮记录

- `project_records/prompts/requirement_change_round01_acceptance_round02_prompt.md`（保存本 Prompt 完整原文）
- `project_records/review_reports/requirement_change_round01_acceptance_round02_report.md`
- `project_records/session_logs/requirement_change_round01_acceptance_round02_log.md`
- `project_records/command_outputs/requirement_change_round01_acceptance_round02_quality_output.md`
- `project_records/git_history/requirement_change_round01_acceptance_round02_git_history.md`
- 若发现并修复缺口：更新对应源码、测试、README、architecture 和 requirements
  traceability matrix
- 只有证据变化时才更新 `docs/需求变更与扩展登记.md`；不得机械改写已完成内容

Review report 必须逐项列出 A1-H5 和 REQ-001 的状态、证据、缺口、严重级别及结论。Session
log 必须记录目标、关键决策、实际命令、修改、未完成项和 3W1H。Quality
output 只记录脱敏结果，不记录秘密。

Review
report 还必须包含独立章节：项目定位、Python/uv、依赖版本、分层与异步、三存储契约、五类实体与关系、目录结构、安全边界、教学与 Git 要求。最终附上两份“零遗漏核对表”：

1. 《需求说明文档》逐条核对表，包含文档章节/编号、原要求摘要、证据和状态。
2. 《需求变更与扩展登记》逐条核对表，包含需求描述 1-4、实现步骤 1-3、验收标准 1-6、证据和状态。

缺少任一核对行时，本轮报告不得写“满足所有要求”。

## Git 要求

提交前执行：

```text
git status --short
git diff --name-only
git diff --check
git check-ignore .env .env.dev .env.test .env.prod
git ls-files ".env*"
```

禁止使用 `git add .` 或 `git add -A`。逐文件暂存本轮记录和必要修复，然后必须执行：

```text
git diff --cached --name-only
git diff --cached --check
git diff --cached
```

暂存区不得包含：

- `.env`、`.env.dev`、`.env.test`、`.env.prod`
- `data/`、`logs/`、数据库、导出文件、缓存、容器数据
- 当前既有 `uv.lock` 镜像源改动
- 旧的 `acceptance_round02_external_integration_report.md`
- 任何与本轮检验无关的用户改动

若未发现代码缺陷，只提交检验记录：

```text
docs: record second post-change acceptance
```

若发现并修复缺陷，主提交信息：

```text
fix: complete second post-change acceptance
```

仅当所有自动化、真实三环境、prod
MySQL、交叉隔离、清理和用户要求的人工检验均通过，且无未说明 P1/P2，才允许创建 annotated
tag：

```text
requirement-change-round01-acceptance-round02-v1
```

Tag message：

```text
Complete second acceptance after REQ-001
```

主提交和 tag 后再编写 Git history，允许独立纯记录提交：

```text
docs: record second post-change acceptance git history
```

最终必须分别说明本轮提交后的状态和保留的用户基线改动，不得为了工作区干净而提交、删除或还原用户改动。

## 停止条件

- 需求文档与实现存在实质冲突：记录冲突和最小兼容策略，不擅自扩大范围。
- 发现秘密进入输出或暂存区：立即停止继续记录，取消相关暂存并报告风险，不再次打印秘密。
- 隔离 MySQL 不可用、prod 核心流程失败、交叉隔离未证明或清理非零：本轮判定阻塞，不得用 mock/SQLite 降低标准。
- 自动化无法证明的人工交互尚未由用户确认：标记“待人工确认”，不得伪造通过证据。
- 同一缺陷修复两次仍失败：停止完成提交和 tag，保留现场并说明人工介入方案。

## 最终输出

完成后输出：

1. 项目定位、技术栈/版本、Python 3.10、uv、架构/异步、目录和教学要求的逐项结论。
2. 三种存储后端统一契约、五类实体字段/关系/级联的逐项结论。
3. A1-H5 和 REQ-001 的逐项结论及关键证据。
4. 第二次人工检验项目的用户确认状态。
5. dev/test/prod 业务流程、数据源和秘密隔离结论。
6. prod 隔离 MySQL 来源、事务、写入位置、交叉隔离和零残留证据。
7. Python 双版本、依赖、smoke、专项 pytest、三存储契约、ruff、全量 pytest 和 diff
   check 结果。
8. 两份零遗漏核对表的通过/失败/阻塞/待人工数量。
9. 发现并修复的 P1/P2/P3 问题；若无则明确写“未发现”。
10. 新增/修改文件清单。
11. 主提交 hash、Git history 提交 hash、tag 对象和 tag 指向；若阻塞则说明未创建原因。
12. 敏感文件未跟踪证明、最终 Git 状态和保留的用户基线改动。
13. 已知风险与剩余人工工作。
14. 提示：`请人工确认需求变更后的第二次检验结果后，再决定是否进入下一项。`
