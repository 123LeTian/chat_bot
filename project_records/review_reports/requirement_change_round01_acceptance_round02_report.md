# REQ-001 需求变更后第二次完整验收报告

## 结论

本轮发现并修复 1 个 P2 验收证据缺口：原三环境脚本使用旧前缀、业务链不完整且只检查
users 残留。修复后，自动化、Python 3.10 等价核心矩阵和隔离 MySQL 三环境真流通过。
用户随后完成了第二次人工检验的模型管理、会话、预设、真实对话和历史导航路径，发现并
修复模型身份答非所问、Prompt 层级与口吻不一致、`/help -> /menu` 未直接返回主菜单、
历史页纯数字绕过 `l` 操作契约等问题。修复后全量自动化为 `196 passed, 1 skipped`。
最终验收状态仍为 **部分人工待复核**：M2/M7/M9 没有本轮人工证据，修复路径需重启后
复测，精确 frozen 命令仍受用户锁定镜像 TLS EOF 阻塞。本轮创建修复与记录提交，但不创建
完成验收 tag。

## 3W1H

| What | Why | Who | How |
|---|---|---|---|
| 全文需求、A1-H5、REQ-001、三存储、五实体、工程/Git 验收 | 防止功能表通过但真实环境、清理或交付约束遗漏 | Codex 自动审计与运行；用户人工 TUI | 静态追踪、双版本测试、真实 MySQL、最小修复、脱敏记录 |

## 工程与架构专项

| 专项 | 证据 | 状态 |
|---|---|---|
| 项目定位 | README；仅 TUI 实现，Web 仅包边界 | 通过 |
| Python/uv | `requires-python >=3.10`；3.12.13；3.10.20 核心 46 passed；lock check 通过 | 通过 |
| 依赖版本 | LangChain 三包精确版本一致；直接依赖集合一致；cryptography 为 MySQL 8 认证依赖 | 通过 |
| 分层与异步 | core 不依赖 TUI；TUI 不实例化存储；astream/to_thread/异步数据库 | 通过 |
| 三存储契约 | 抽象契约、工厂拒绝非法值；SQLite/File 自动化；MySQL 真流 | 通过 |
| 五实体与关系 | Schema、三 DDL/序列化、CRUD/唯一性/排序/级联/UTC 测试 | 通过 |
| 目录结构 | 根配置、config/src 各层/ui web/tests/scripts/docs/交付文件均存在 | 通过 |
| 安全边界 | 环境单选、日志递归脱敏、参数化 SQL、忽略规则、mock 默认 | 通过 |
| 教学与 Git | README 安装/环境/初始化/TUI/测试边界；本报告与 log 含 3W1H；基线保留 | 通过 |

## A1-H5 逐项结论

| 编号 | 状态 | 实现/测试/运行证据 | 缺口 | 严重级别与结论 |
|---|---|---|---|---|
| A1 | 通过 | `SessionChatMessageHistory(BaseChatMessageHistory)`；两轮真流上下文断言 | 无 | 无；通过 |
| A2 | 通过 | `astream`、chunk/done 拼接；TUI 流测试 | 无 | 无；通过 |
| A3 | 通过 | aiomysql/aiosqlite；File/export/log/input 异步边界测试 | 无 | 无；通过 |
| A4 | 通过 | base URL/key/model 配置；环境秘密边界测试 | 无 | 无；通过 |
| A5 | 通过 | 原子准备/提交、持久化切换与失败回滚测试；真流切换 | 无 | 无；通过 |
| B1 | 通过 | 创建与唯一性契约测试 | 无 | 无；通过 |
| B2 | 通过 | UserManager 切换与 TUI 测试 | 无 | 无；通过 |
| B3 | 通过 | confirm=True 与五实体级联清理 | 无 | 无；通过 |
| B4 | 通过 | 双用户隔离测试；三环境交叉不可见 | 无 | 无；通过 |
| C1 | 通过 | UUID session、创建流程测试 | 无 | 无；通过 |
| C2 | 通过 | 加载历史及继续对话测试 | 无 | 无；通过 |
| C3 | 通过 | 当前用户列表/字段渲染测试 | 无 | 无；通过 |
| C4 | 通过 | 自动标题、真流重命名、TUI 测试 | 无 | 无；通过 |
| C5 | 通过 | 二次确认与消息级联 | 无 | 无；通过 |
| C6 | 通过 | 用户消息先存、AI 流后存、失败保留测试 | 无 | 无；通过 |
| C7 | 通过 | 首条消息前 30 字符；三环境真流断言 | 无 | 无；通过 |
| D1 | 通过 | 五个内置预设；共享只读测试 | 无 | 无；通过 |
| D2 | 通过 | 私有预设 CRUD/隔离/回退测试 | 无 | 无；通过 |
| D3 | 通过 | preset/None 会话路径测试 | 无 | 无；通过 |
| D4 | 通过 | TUI 预设完整路由及第二次人工检验 | 修复后需重启复测 | 无；功能通过 |
| E1 | 通过 | 当前用户限定搜索；真流两条命中 | 无 | 无；通过 |
| E2 | 通过 | usage 优先、mock 0/0、会话累计测试 | 无 | 无；通过 |
| F1 | 通过 | Markdown 元数据/完整四消息/顺序断言 | 无 | 无；通过 |
| F2 | 通过 | 安全文件名、用户目录、穿越防护测试 | 无 | 无；通过 |
| G1 | 通过 | 超时、重试成功/耗尽、取消测试 | 无 | 无；通过 |
| G2 | 通过 | JSONL、并发、flush、失败传播、递归脱敏 | 无 | 无；通过 |
| G3 | 通过 | Pydantic 完整树、优先级、环境秘密隔离 | 无 | 无；通过 |
| H1 | 通过 | UIProtocol 可导入；无 Web 框架/实现 | 无 | 无；接口预留通过 |
| H2 | 通过 | DTO、gather 并发、单模型失败隔离、零真实 API | 无 | 无；mock/stub 通过 |
| H3 | 通过 | DTO/Protocol/NotImplemented；无 OCR 依赖 | 无 | 无；接口预留通过 |
| H4 | 通过 | DTO/Protocol/NotImplemented；无语音依赖 | 无 | 无；接口预留通过 |
| H5 | 通过 | 安全 registry；危险名称拒绝；无执行路径 | 无 | 无；接口预留通过 |

## REQ-001 结论

| 要求 | 证据 | 状态 |
|---|---|---|
| APP_ENV 精确 dev/test/prod、缺失 dev、非法立即失败 | 参数化配置测试 | 通过 |
| 五级优先级与 YAML 深合并 | 配置专项 13 passed | 通过 |
| 不默认读通用 .env；显式 env_path 不绕过合法性 | ConfigManager 代码与测试 | 通过 |
| 三环境 YAML/dotenv 模板/模型/数据源独立 | 配置文件、哨兵测试、真实三环境 | 通过 |
| prod MySQL 必需项受控失败且不泄密 | 配置/日志测试 | 通过 |
| 默认 pytest 固定 test/mock/临时资源 | 宿主 APP_ENV=prod 下 181 passed, 1 skipped | 通过 |

## 真实三环境与 MySQL

| 环境 | 数据源/模型 | 业务流 | 隔离/清理 | 状态 |
|---|---|---|---|---|
| dev | 独立 dev SQLite / mock | 预设、两轮、切换、搜索、重命名、导出 | 仅见 dev marker；精确用户清理 | 通过 |
| test | 独立 test SQLite / mock | 同上；全量 pytest | 仅见 test marker；精确用户清理 | 通过 |
| prod | 专用 mysql:8.4 / mock | 同上；独立查询五实体真实写入 | rollback=0；五表 round02 marker=0 | 通过 |

prod 容器镜像与运行态只读检查通过。数据库位置由加载后的 prod 配置与独立连接
`SELECT DATABASE()` 一致性断言证明；没有打印数据库连接信息。dev/test marker 在
prod 始终不可见。首次失败产生的 1 个 dev 用户按精确 ID 清理，最终真流清理通过。

## TUI 第二次人工检验

| 编号 | 项目 | 状态 |
|---|---|---|
| M1 | 启动、主菜单、退出/返回、无重复提示 | 已检验并修复嵌套 `/menu`；待重启复测 |
| M2 | 创建/切换/删除用户及确认 | 本次记录未覆盖 |
| M3 | 会话新建/加载/重命名/删除及分页边界 | 已检验新建/加载；修复纯数字误加载；其余待复核 |
| M4 | 内置/自定义/无预设及管理 | 已检验多个内置预设和自定义模型 |
| M5 | 两轮 thinking/逐 token/标签/标题/token 展示 | 已检验真实 API、标签、标题、token；保留 token 展示 |
| M6 | 模型切换成功、失败回滚、重启恢复 | 已检验连接测试；切换失败与重启恢复待复核 |
| M7 | 搜索、单个/批量导出及内容 | 本次记录未覆盖 |
| M8 | 中英文序号、空/长输入、Ctrl+C/EOF、异常恢复 | 已检验菜单/序号错误；其余待复核 |
| M9 | 环境名显示且无秘密 | 本次记录未覆盖 |

## 缺陷

| 编号 | 严重级别 | 证据 | 修复 | 状态 |
|---|---|---|---|---|
| ACC-R02-01 | P2 | 旧脚本 round01、单轮、users-only 残留检查 | 完整 round02 三环境链、五实体查询、失败清理、回归测试 | 通过 |
| MAN-R02-01 | P1 | 模型身份问题被角色 Prompt 覆盖，回答成“资深软件工程师” | 三层 Prompt、权威运行时模型信息、确定性自然语言身份回答 | 自动化通过，待人工复测 |
| MAN-R02-02 | P1 | 历史会话内 `/help -> /menu` 返回历史页而非主菜单 | 导航结果从聊天循环逐层传播到历史页 | 自动化通过，待人工复测 |
| MAN-R02-03 | P2 | 历史页纯数字可绕过界面声明的 `l -> 序号` 流程 | 移除隐藏快捷路径并显示具体错误 | 自动化通过，待人工复测 |
| MAN-R02-04 | P2 | 本地身份回答口吻机械且与角色不一致 | 中英文、内置角色自然措辞；Prompt 禁止客服套话和重复自述 | 自动化通过，待人工复测 |

未发现 P0 或 P3。脚本调试中的参数和 Memory 断言错误均在两次修正内解决。

## 零遗漏核对表一：《需求说明文档》

| 章节/编号 | 原要求摘要 | 证据 | 状态 |
|---|---|---|---|
| 1-名称 | langchain-chat | pyproject/README | 通过 |
| 1-定位 | LangChain 多轮会话教学项目 | README/代码 | 通过 |
| 1-语言 | Python 3.10+ | pyproject；3.10.20 | 通过 |
| 1-架构 | 五层分层 | src 依赖审查 | 通过 |
| 1-异步 | asyncio 全链路 | 代码/异步测试 | 通过 |
| 1-交互 | 当前 TUI，Web 后期 | src/ui；无 Web 框架 | 通过 |
| 1-Git | 每步 commit/tag 可回退 | 历史 tags | 通过 |
| 1-环境 | uv | lock/check/README | 通过 |
| 1-教学 | 3W1H/中文说明/确认 | README、本报告/log | 通过 |
| 2.1-langchain | 1.3.11 | 三依赖清单 | 通过 |
| 2.1-core | 1.4.8 | 三依赖清单 | 通过 |
| 2.1-openai | 1.3.2 | 三依赖清单 | 通过 |
| 2.2-aiosqlite | SQLite 异步 | 依赖/后端 | 通过 |
| 2.2-aiomysql | MySQL 异步 | 依赖/真流 | 通过 |
| 2.3-rich | TUI 渲染 | 依赖/TUI | 通过 |
| 2.3-prompt_toolkit | 异步输入 | 依赖/TUI | 通过 |
| 2.4-pydantic | Schema 校验 | schemas/tests | 通过 |
| 2.4-settings | 类型安全配置 | config/tests | 通过 |
| 2.4-dotenv | 环境文件加载 | config/tests | 通过 |
| 2.4-pyyaml | YAML | config/presets/tests | 通过 |
| 2.5-pytest | 测试 | 181 passed | 通过 |
| 2.5-asyncio | 异步测试 | pytest 配置 | 通过 |
| 2.5-ruff | Lint | All checks passed | 通过 |
| A1 | 正式 Memory 多轮 | A1 证据 | 通过 |
| A2 | astream 流式 | A2 证据 | 通过 |
| A3 | 全链异步 | A3 证据 | 通过 |
| A4 | OpenAI-compatible 可配 | A4 证据 | 通过 |
| A5 | 会话模型切换保历史 | A5 证据 | 通过 |
| B1 | 创建/唯一 | B1 证据 | 通过 |
| B2 | 切换用户 | B2 证据 | 通过 |
| B3 | 确认删除/级联 | B3 证据 | 通过 |
| B4 | 用户隔离 | B4 证据 | 通过 |
| C1 | 新建/唯一 ID | C1 证据 | 通过 |
| C2 | 加载历史继续 | C2 证据 | 通过 |
| C3 | 列表完整字段 | C3 证据 | 通过 |
| C4 | 自动/手动标题 | C4 证据 | 通过 |
| C5 | 确认删除/消息级联 | C5 证据 | 通过 |
| C6 | 自动持久化/失败保留 | C6 证据 | 通过 |
| C7 | 首条前 30 字符 | C7 证据 | 通过 |
| D1 | 内置共享预设 | D1 证据 | 通过 |
| D2 | 私有预设 CRUD | D2 证据 | 通过 |
| D3 | 预设/不使用预设 | D3 证据 | 通过 |
| D4 | TUI 管理菜单 | D4 自动化；人工见 M4 | 通过 |
| E1 | 当前用户消息搜索 | E1 证据 | 通过 |
| E2 | 轮次/累计 token | E2 证据 | 通过 |
| F1 | 完整 Markdown | F1 证据 | 通过 |
| F2 | 用户导出路径/日期 | F2 证据 | 通过 |
| G1 | 超时重试 | G1 证据 | 通过 |
| G2 | JSON 日志 | G2 证据 | 通过 |
| G3 | 配置/秘密分离 | G3 证据 | 通过 |
| H1 | UI 协议/Web 预留 | H1 证据 | 通过 |
| H2 | 并行对比 | H2 mock/stub 证据 | 通过 |
| H3 | 多模态接口预留 | H3 证据 | 通过 |
| H4 | 音频接口预留 | H4 证据 | 通过 |
| H5 | Tool 接口预留 | H5 证据 | 通过 |
| 4.1-抽象 | StorageBackend 统一接口 | abstract tests | 通过 |
| 4.1-工厂 | 配置创建后端 | factory tests | 通过 |
| 4.1-三后端 | SQLite/MySQL/File | 契约/真流 | 通过 |
| 4.2-切换 | sqlite/mysql/file 配置 | factory/config | 通过 |
| 4.3-User | 全字段/唯一 | Schema/三后端 | 通过 |
| 4.3-Session | 全字段/token/FK | Schema/三后端 | 通过 |
| 4.3-Message | 全字段/role/token | Schema/三后端 | 通过 |
| 4.3-Preset | 全字段/可空用户 | Schema/三后端 | 通过 |
| 4.3-UserConfig | 全字段/用户 key 唯一 | Schema/三后端 | 通过 |
| 4.4-U-S | User 1:N Session | FK/级联测试 | 通过 |
| 4.4-S-M | Session 1:N Message | FK/级联测试 | 通过 |
| 4.4-U-P | User 1:N Preset | FK/隔离测试 | 通过 |
| 4.4-P-S | Preset 1:N Session 可空 | SET NULL 测试 | 通过 |
| 4.4-U-C | User 1:N UserConfig | 唯一/级联测试 | 通过 |
| 5-root/config | env 模板、YAML、config 目录 | 路径审查 | 通过 |
| 5-data | runtime/SQLite ignored | gitignore/check-ignore | 通过 |
| 5-src-core | main 与六个 core 模块 | 路径/导入 | 通过 |
| 5-src-models | schemas | 路径/测试 | 通过 |
| 5-src-storage | base/factory/三后端 | 路径/测试 | 通过 |
| 5-src-interface | UI/H2-H5 协议 | 路径/测试 | 通过 |
| 5-src-ui | TUI 与 web 预留 | 路径/测试 | 通过 |
| 5-tests | 全测试目录 | 181 passed, 1 skipped | 通过 |
| 5-scripts | init_db/验收脚本 | 路径/真流 | 通过 |
| 5-docs | architecture 等 | 路径/审查 | 通过 |
| 5-delivery | pyproject/requirements/README/gitignore | 路径/一致性 | 通过 |

表一计数：通过 80，失败 0，阻塞 0，待人工确认 0。

## 零遗漏核对表二：《需求变更与扩展登记》

| 条目 | 原要求摘要 | 证据 | 状态 |
|---|---|---|---|
| 描述1 | 三套独立业务配置 | 三环境 YAML/真流 | 通过 |
| 描述2 | 三套独立敏感信息 | dotenv 单选哨兵测试 | 通过 |
| 描述3 | APP_ENV 一键切换 | 参数化环境测试 | 通过 |
| 描述4 | 配置和数据源真实隔离 | 三环境交叉查询 | 通过 |
| 步骤1 | APP_ENV + env YAML + env dotenv | ConfigManager/文件 | 通过 |
| 步骤2 | 基础配置 + 环境覆盖合并 | 深合并/优先级测试 | 通过 |
| 步骤3 | 三环境分别配置并冒烟 | round02 真流 | 通过 |
| 验收1 | dev SQLite/便宜模型/用户对话导出 | dev flow | 通过 |
| 验收2 | test 独立库/pytest | test flow；181/1 | 通过 |
| 验收3 | prod MySQL/正式或模拟/核心流 | mysql:8.4 mock flow | 通过 |
| 验收4 | 三 dotenv 不串读 | 三哨兵/进程优先级测试 | 通过 |
| 验收5 | 三数据库隔离 | cross isolation/MySQL 查询 | 通过 |
| 验收6 | README/architecture 切换说明 | 文档审查 | 通过 |

表二计数：通过 13，失败 0，阻塞 0，待人工确认 0。

## Git、安全与剩余工作

- 真实 `.env*` 均 ignored 且未跟踪；仅四个 example 被跟踪。
- 用户 `uv.lock` 镜像重写和旧外部报告完整保留在基线状态。
- 本轮新增/修改：验收脚本、集成测试、README、architecture、matrix、变更登记，
  prompt/report/log/quality/Git history。
- 本轮创建人工检验修复提交和 Git history 回填提交；真实 hash 见 Git history 记录。
- 完成验收 tag 暂不创建。
- 剩余人工工作：重启后复测本轮修复，补 M2/M7/M9 及 M3/M6/M8 未覆盖项；镜像恢复后
  重跑精确 frozen 命令。
