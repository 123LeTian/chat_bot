# 第一次需求变更与扩展 Prompt - REQ-001 多环境配置隔离

## User Request

项目主体功能和第三轮人工检验已经完成。现在执行第一次需求变更与扩展 `REQ-001`：实现 dev /
test / prod 多环境配置、敏感信息和数据源隔离。只完成本次登记项，不扩展其他需求。

## 开始前必须恢复并核对上下文

先读取并以以下文件为准：

- `docs/需求变更与扩展登记.md`
- `docs/需求说明文档.md`
- `docs/architecture.md`
- `docs/implementation_plan.md`
- `docs/requirements_traceability_matrix.md`
- `src/core/config_manager.py`
- `src/main.py`
- `config.yaml`
- `.env.example`
- `.gitignore`
- `tests/test_config_logging.py`
- `tests/test_integration_flow.py`

执行并记录当前 Git 基线：

```text
git status --short --branch
git branch --show-current
git rev-parse HEAD
git log -5 --oneline --decorate
git tag --list
git check-ignore .env
git ls-files .env
```

编写本 Prompt 时观察到的基线为：

- 当前分支：`master`
- 当前 HEAD：`ce89aaf docs: record third-round acceptance git history`
- 已有用户改动：`src/core/model_manager.py`、`tests/test_model_manager.py`、`uv.lock`
- 已有未跟踪文件：`docs/需求变更与扩展登记.md`、`project_records/review_reports/acceptance_round02_external_integration_report.md`

执行时必须重新核对，实际状态可能已经变化。不得还原、覆盖、格式化或误提交用户既有改动。`docs/需求变更与扩展登记.md`
是本轮需求依据，也是本轮允许更新和纳入提交的文件；其余既有基线改动除非是完成 REQ-001 的必要内容，否则不得暂存。

## 安全与执行边界

1. 不要读取、打印、记录或提交任何 `.env`、`.env.dev`、`.env.test`、`.env.prod`
   的完整内容。
2. 不要把 API
   Key、数据库密码、连接字符串或真实 token 写入日志、README、项目记录、测试输出或 Git。
3. 所有真实环境文件必须被 Git 忽略；只允许提交无敏感值的 `.env.*.example` 模板。
4. 默认测试必须使用 mock/fake 模型和临时目录，不得调用真实 LLM API，不得连接生产数据库。
5. 不得为了验证 prod 配置而连接或写入真实生产库；prod 冒烟必须使用经确认的隔离非生产 MySQL，LLM 部分允许使用受控 mock，以满足登记中的“正式模型或模拟”。
6. `APP_ENV` 只允许 `dev`、`test`、`prod`。缺失时采用文档明确的安全默认值
   `dev`；非法值必须立即报错，禁止静默回退。
7. 不要重新 `git init`，不要重做 Step 0-Step 9，不要移动或删除已有 tag。
8. 不引入与多环境配置无关的框架或依赖，不进行无关重构。
9. 不使用 `git add .` 或 `git add -A`；必须逐文件暂存并审查暂存清单。
10. 测试和记录中的配置值只报告“已配置/未配置”或脱敏值，不回显秘密原文。

## 本轮目标

1. 支持通过进程环境变量 `APP_ENV=dev|test|prod` 选择运行环境，无需修改代码。
2. 支持基础配置 `config.yaml` 与仓库根目录环境覆盖配置 `config.{env}.yaml` 深度合并。
3. 支持每个环境独立加载 `.env.{env}` 敏感配置，并保证环境之间不会串读。
4. 保持进程环境变量拥有最高优先级，便于部署平台安全注入秘密。
5. dev、test、prod 使用彼此隔离的数据源，并用实际读写证明 dev/test 不会触达 prod MySQL。
6. 保持现有 `ConfigManager` 调用方式和 TUI 主流程兼容，不破坏现有配置映射契约。
7. 用自动化测试证明配置合并、密钥隔离、数据库隔离、非法环境拒绝和既有功能回归。
8. 更新文档、需求状态、追踪矩阵和本轮项目记录。

## 配置加载契约

必须把加载顺序实现并写入文档，后加载项覆盖先加载项：

```text
代码安全默认值
  < config.yaml
  < config.{APP_ENV}.yaml
  < .env.{APP_ENV}
  < 进程环境变量
```

具体要求：

- `APP_ENV` 的选择只来自进程环境变量或未来明确实现的启动参数，不得从某个 `.env.{env}`
  反向决定自身环境。
- 环境 YAML 使用现有 `_deep_merge`
  或等价的结构化深度合并，嵌套字段覆盖不能抹掉同级未覆盖字段。
- 不再默认混读通用 `.env`。如为向后兼容保留通用
  `.env`，必须有明确、经过测试且不会跨环境污染的规则；优先实现严格的 `.env.{env}`
  单文件加载。
- Pydantic 类型校验必须继续覆盖合并后的完整配置树。
- 配置异常不得包含秘密值、完整连接字符串或 `.env` 内容。
- `ConfigManager` 应暴露当前选中的环境，或在返回配置中提供类型安全的
  `app.env`，使日志和诊断可以只报告环境名称。
- 现有显式 `env_path`
  测试注入能力如被保留，其优先级和用途必须清楚，且不得绕过环境合法性校验。

## 环境文件要求

创建无敏感信息、可提交的配置：

- `config.dev.yaml`
- `config.test.yaml`
- `config.prod.yaml`
- `.env.dev.example`
- `.env.test.example`
- `.env.prod.example`

建议的安全基线：

- dev：SQLite，路径独立，例如
  `data/dev/sqlite/app.db`；业务配置使用明确的低成本开发模型，自动化验收可用同名受控 mock 避免真实计费。
- test：独立临时/测试 SQLite 路径，默认
  `MOCK_MODE=true`，不得依赖真实 API 或共享 dev 数据。
- prod：MySQL 配置仅使用环境变量占位，默认不包含任何真实主机、账号或密码；使用正式模型配置或受控模拟模型。验收必须连接经确认的隔离非生产 MySQL，不能用配置解析、mock 数据库或工厂构造代替核心功能冒烟。

必须更新 `.gitignore`：忽略 `.env.dev`、`.env.test`、`.env.prod`
以及将来同类真实环境文件，同时显式保留 `.env.example` 和 `.env.*.example`。用
`git check-ignore` 验证真实文件被忽略、模板未被忽略。

## 必须创建或更新

- `src/core/config_manager.py`
- `src/main.py`（仅在启动参数、环境展示或入口传递确有需要时修改）
- `config.yaml`
- `config.dev.yaml`
- `config.test.yaml`
- `config.prod.yaml`
- `.env.dev.example`
- `.env.test.example`
- `.env.prod.example`
- `.gitignore`
- `tests/test_config_logging.py`
- `tests/test_integration_flow.py`（用于环境级流程隔离，或创建职责更清晰的专项测试文件）
- `README.md`
- `docs/architecture.md`
- `docs/implementation_plan.md`
- `docs/requirements_traceability_matrix.md`
- `docs/需求变更与扩展登记.md`
- `project_records/prompts/requirement_change_round01_multi_environment_prompt.md`
- `project_records/session_logs/requirement_change_round01_multi_environment_log.md`
- `project_records/command_outputs/requirement_change_round01_multi_environment_quality_output.md`
- `project_records/git_history/requirement_change_round01_multi_environment_git_history.md`

不要机械修改所有文件；若某文件无需修改，在 session
log 中说明原因。Prompt 文件必须保存本提示词完整原文，不得只存摘要。

## 测试与验收要求

自动化测试至少覆盖：

1. 未设置 `APP_ENV` 时明确选择 `dev`。
2. `APP_ENV=dev|test|prod` 分别加载正确的环境 YAML。
3. 非法值、空白值、大小写错误按约定受控失败，不静默选择其他环境。
4. 深度合并保留基础配置中未被环境文件覆盖的嵌套字段。
5. `.env.dev`、`.env.test`、`.env.prod`
   各自只影响对应环境；用不同的虚构哨兵值证明不会串读。
6. 进程环境变量覆盖当前环境的 `.env.{env}`，且测试输出不泄露哨兵秘密。
7. dev 和 test 使用不同 SQLite 数据库路径；切换环境后，测试写入的数据彼此不可见。
8. prod 配置缺少必需 MySQL 参数时受控失败；完整验收必须连接用户明确确认或本轮创建的隔离非生产 MySQL，绝不连接真实生产库。
9. 在 dev、test、prod 分别写入带唯一环境前缀的测试数据，再分别查询，证明三个环境只读写各自数据源；特别证明 dev/test 操作前后 prod
   MySQL 中没有对应数据。
10. prod 使用真实隔离 MySQL 完成创建用户 -> 发起受控 mock 对话 -> 导出会话的核心功能冒烟，并在
    `finally` 中清理本轮测试数据。
11. prod MySQL 的测试数据统一使用 `requirement_change_round01_`
    前缀；清理后必须查询确认零残留，不得删除其他数据。
12. 默认 pytest 始终使用 test/mock/临时资源，不受开发者本机 `APP_ENV`
    或真实环境文件污染。
13. 现有显式
    `project_root`、`config_path`、`logging_config_path`、环境覆盖和完整 Pydantic 校验行为不回归。

按顺序执行并保存真实输出摘要和退出码：

```text
uv run python -m src.main --smoke
uv run pytest -q tests/test_config_logging.py
uv run pytest -q tests/test_integration_flow.py
uv run ruff check .
uv run pytest -q
git diff --check
```

另外必须完成三环境冒烟和交叉隔离验证：

- dev：使用独立 dev
  SQLite 和低成本模型配置（验收调用可使用受控 mock），验证创建用户 -> 发起对话 -> 导出会话。
- test：使用独立测试数据源运行全量 pytest，确认零失败且没有真实 API 调用。
- prod：连接经确认的隔离非生产 MySQL，使用正式模型配置或受控 mock 模型，验证创建用户 -> 发起对话 -> 导出会话；必须验证事务、数据写入位置和最终清理结果。
- 交叉隔离：为三个环境使用不同的唯一标识执行写入和查询，证明 dev、test、prod 数据互不可见，并确认 dev/test 流程没有在 prod
  MySQL 产生任何记录。

如果没有可确认的隔离非生产 MySQL，优先检查用户已有的隔离测试实例；若 Docker 可用，允许创建本轮专用 MySQL 容器、专用数据库和随机测试密码，且不得影响其他容器。仍无法获得隔离 MySQL 时，本轮必须判定为“阻塞/未完成”：不得把 REQ-001 标为完成，不得勾选全部验收项，不得创建完成提交或 tag。不能用 mock
MySQL、SQLite、配置解析成功或“连接成功”代替 prod 核心功能冒烟。

## 文档与状态更新

- README 必须给出 Windows PowerShell 和常见 shell 的环境切换示例，但只能使用占位值。
- architecture 必须说明配置分层、优先级、环境选择、秘密边界和数据源隔离。
- implementation plan 增加并完成“第一次需求变更与扩展 /
  REQ-001”，不要继续保留与实际状态冲突的 Step 15 未来描述。
- requirements traceability matrix 新增或更新
  `REQ-001`，列出实现文件、测试证据和准确状态。
- `docs/需求变更与扩展登记.md`
  只有在六项验收标准全部取得真实证据后才能改为“已完成”并全部勾选；否则保持“待实现”或标为“阻塞”，逐项注明缺失证据。
- session log 记录目标、关键决策、配置优先级、实际变更、未完成项和 3W1H。
- quality output 记录命令、退出码、通过/失败/跳过数量及三环境验证证据，不记录秘密。

## Git 要求

提交前执行：

```text
git status --short
git diff --name-only
git diff --check
git check-ignore .env.dev .env.test .env.prod
git ls-files ".env*"
```

逐个暂存本轮文件，随后必须执行：

```text
git diff --cached --name-only
git diff --cached --check
git diff --cached
```

确认暂存区不包含：

- `.env`、`.env.dev`、`.env.test`、`.env.prod`
- `data/`、`logs/`、数据库文件、缓存
- 用户既有且与 REQ-001 无关的源码、测试、锁文件或报告改动

主提交信息：

```text
feat: add isolated multi-environment configuration
```

仅当登记中的六项验收标准全部满足、隔离 MySQL
prod 核心冒烟成功、三环境交叉隔离成功、测试数据清理完成，且不存在未说明的 P1/P2 问题时，才允许创建主提交和 annotated
tag：

```text
requirement-change-round01-multi-env-v1
```

Tag message：

```text
Implement REQ-001 isolated dev test and prod configuration
```

主提交和 tag 创建后，编写
`project_records/git_history/requirement_change_round01_multi_environment_git_history.md`，记录基线、暂存清单、验证结果、主提交完整 hash、tag 对象和解引用提交。该文件允许使用独立纯记录提交：

```text
docs: record first requirement change git history
```

不得为了获得“干净工作区”而提交、删除或还原用户既有改动。最终必须分别说明“本轮提交后状态”和“保留的用户基线改动”。

## 停止条件

- 如果需求文档与当前实现发生实质冲突，先记录冲突和最小兼容策略，不得擅自扩大范围。
- 如果发现任何真实秘密已进入 Git 暂存区或输出，立即取消相关暂存、停止记录秘密并报告风险；不要把秘密再次打印出来。
- 同一实现或命令失败最多修复两次；仍失败则停止完成提交和打 tag，保留现场并给出人工介入建议。
- 隔离非生产 MySQL 不可用、prod 核心冒烟未通过、三环境交叉隔离未证明或测试数据未清理，任一情况都属于本轮未完成，不得降低验收标准。
- 本轮完成后不要自动开展第二条需求变更或其他功能。

## 最终输出

完成后输出：

1. REQ-001 实现摘要和配置优先级。
2. dev / test / prod 隔离验证结论。
3. smoke、ruff、专项 pytest、全量 pytest 和 `git diff --check` 结果。
4. 隔离非生产 MySQL 来源、prod 核心冒烟、三环境交叉隔离和测试数据清理证据。
5. 新增/修改文件清单。
6. 主提交 hash、Git history 提交 hash、tag 名称及 tag 指向。
7. 敏感文件未跟踪证明和最终 Git 状态。
8. 保留的用户既有改动。
9. 已知风险与剩余工作。
10. 提示：`请人工确认第一次需求变更与扩展后，再决定是否进入下一项。`
