# 第一轮需求验收报告

日期：2026-07-12

## 总体结论

总体结论：**有条件通过**。

建议：在修复并复验 A3 同步日志 IO 问题前，不应宣布 v1.1 完全验收通过，也不
建议无条件进入下一阶段；下一阶段规划可以并行开展。真实 LLM 和 MySQL 的部署
可用性仍属于尚未验证的外部环境事项。

功能需求共 32 项：通过 31 项、部分通过 1 项、失败 0 项、阻塞 0 项、不适用
0 项。外部验证阻塞单独列出，不与功能需求重复计数。

严重程度统计：P0 0 项、P1 0 项、P2 2 项、P3 2 项。

## 问题清单

### P2：A3 同步日志写入阻塞事件循环

- 表现：异步核心流程调用 `StructuredLogger.log_event()`，后者执行同步的
  `mkdir`、`Path.open` 和 `write`。
- 预期：所有文件 IO 都应跨越异步边界。
- 证据：`src/core/logging_manager.py:38-67`；调用位置包括
  `src/core/chat_engine.py:297-315` 以及会话和用户管理器。
- 影响：在慢速或存在争用的文件系统上，日志写入可能阻塞事件循环；普通测试
  通过也不能证明 A3 已完整满足。
- 建议：使用异步队列/写入器或 `asyncio.to_thread`，并增加业务协程不直接执行
  文件写入的测试。

### P2：真实 MySQL 行为尚未验证

- 表现：MySQL 后端存在完整类和接口，但集成测试仅在设置
  `RUN_MYSQL_TESTS=true` 且提供外部连接变量时执行。
- 预期：企业级后端应有可重复执行的集成验证，覆盖建表、CRUD、隔离、级联、
  事务和资源关闭。
- 证据：`src/storage/mysql_backend.py:43-476`、
  `tests/test_storage.py:246-263`；pytest 报告 1 项跳过。
- 影响：真实后端中的 SQL 方言、事务或连接问题可能未被发现。
- 建议：对隔离的一次性 MySQL 实例执行可选集成测试。

### P3：需求追踪文档夸大 A3 状态

- 表现：`docs/requirements_traceability_matrix.md` 将 A3 标为已测试，但未披露
  日志文件 IO 为同步执行。
- 预期：文档应分别描述代码实现、测试覆盖和实际验证状态。
- 证据：矩阵 A3 条目与 `src/core/logging_manager.py:62-67` 不一致。
- 影响：读者可能从绿色测试状态错误推断全链路异步已经完整满足。
- 建议：在后续修复或文档轮次更新矩阵，本轮不修改需求矩阵。

### P3：教学过程证据不完整

- 表现：仓库包含中文注释和大量步骤记录，但无法统一证明每一步均包含 3W1H
  讲解和引导确认。
- 预期：v1.1 第 21 行要求 3W1H 教学、详细中文注释和逐步确认。
- 证据：`docs/需求说明文档.md:21`；代码和历史记录中的覆盖程度不一致。
- 影响：运行风险较低，但教学交付物不能被完整审计。
- 建议：明确可审计的 3W1H 证据标准，并在后续步骤统一执行。

## A-H 逐项追踪矩阵

| 编号 | 需求摘要 | 实现位置 | 测试/验证方式 | 状态 | 证据或缺口 |
|---|---|---|---|---|---|
| A1 | LangChain 多轮记忆/历史 | `src/core/chat_engine.py:73` | `tests/test_chat_engine.py`、集成测试 | 通过 | 使用真实 `BaseChatMessageHistory`，持久化消息会被转换和加载。 |
| A2 | 通过 `astream` 流式输出 | `src/core/chat_engine.py:145`、`src/ui/tui/chat_view.py:48` | 对话、TUI、集成测试 | 通过 | 异步分块和完成事件均有测试。 |
| A3 | 全链路异步 | core/storage/TUI | 完整测试及静态审查 | 部分通过 | 数据库、输入、导出大多异步；`logging_manager.py:62` 仍同步写文件。 |
| A4 | 可配置的 OpenAI 兼容 LLM | `src/core/chat_engine.py:322`、`src/core/config_manager.py:100` | 配置及客户端工厂测试 | 通过 | 使用 fake 验证构造和配置；未调用真实提供商。 |
| A5 | 会话内切换模型并保留历史 | `src/core/session_manager.py:129`、`src/core/chat_engine.py:198` | 会话、对话、TUI 测试 | 通过 | 模型持久化、历史保留和失败原子性均有覆盖。 |
| B1 | 创建唯一用户 | `src/core/user_manager.py:48` | 用户、存储、集成测试 | 通过 | 管理器及存储唯一性已验证。 |
| B2 | 运行时切换用户 | `src/core/user_manager.py:65`、`src/ui/tui/app.py:1267` | 用户及 TUI 测试 | 通过 | 当前用户上下文会同步到各管理器。 |
| B3 | 确认后级联删除用户 | `src/core/user_manager.py:74` | 用户、存储、集成测试 | 通过 | 二次确认及关联数据删除已覆盖。 |
| B4 | 用户隔离 | 管理器及全部存储后端 | 存储、预设、会话、集成测试 | 通过 | 跨用户会话、消息和预设不可见或被拒绝。 |
| C1 | 创建唯一会话 | `src/core/session_manager.py:89`、`src/models/schemas.py:55` | 模型及会话测试 | 通过 | UUID 默认值和新上下文流程已测试。 |
| C2 | 加载历史并继续对话 | `src/core/session_manager.py:107`、`src/core/chat_engine.py:86` | 会话、对话、集成测试 | 通过 | 持久化的 LangChain 历史可重新加载。 |
| C3 | 展示会话元数据列表 | `src/core/session_manager.py:117`、`src/ui/tui/widgets.py:24` | 会话及 TUI 测试 | 通过 | 用户范围和元数据渲染已覆盖。 |
| C4 | 自动及手动重命名 | `src/core/session_manager.py:125`、`:178` | 会话及存储测试 | 通过 | 手动改名和首条消息标题均已测试。 |
| C5 | 确认后删除会话和消息 | `src/core/session_manager.py:146` | 会话及集成测试 | 通过 | 确认机制和级联删除已验证。 |
| C6 | 异常安全的自动保存 | `src/core/session_manager.py:153`、`:184` | 失败路径及集成测试 | 通过 | 用户消息先于 LLM 保存，完整流结束后保存 AI 消息。 |
| C7 | 首条消息前 30 字符标题 | `src/core/session_manager.py:179` | 会话边界测试 | 通过 | 首条用户消息和长度边界已验证。 |
| D1 | 共享系统预设 | `src/core/preset_manager.py:43`、`config/presets.yaml` | 预设及集成测试 | 通过 | 幂等初始化和更新已测试。 |
| D2 | 隔离的用户预设 CRUD | `src/core/preset_manager.py:84` | 预设及集成测试 | 通过 | CRUD、所有权和系统预设保护已覆盖。 |
| D3 | 选择预设或不使用预设 | `src/core/session_manager.py:89`、`:135` | 会话及 TUI 测试 | 通过 | 可选预设会持久化。 |
| D4 | TUI 预设管理 | `src/ui/tui/app.py:1222` | TUI 路由和表单测试 | 通过 | 列表、新建、编辑、删除路径有自动化证据。 |
| E1 | 用户范围搜索及所属会话 | `src/core/session_manager.py:256` | 会话、集成、TUI 测试 | 通过 | 结果按用户隔离并补充会话信息。 |
| E2 | 单轮及累计 Token | `src/core/chat_engine.py:246`、`src/core/session_manager.py:272` | 对话、会话、集成测试 | 通过 | 解析、显示和累计已覆盖；内置 mock 按设计返回零。 |
| F1 | 完整 Markdown 导出 | `src/core/session_manager.py:304` | 会话及集成测试 | 通过 | 元数据、消息和 Token 内容已检查。 |
| F2 | 用户导出路径、标题和日期 | `src/core/session_manager.py:304` | 路径及隔离测试 | 通过 | 用户名目录、文件名和日期有断言。 |
| G1 | 可配置超时和重试 | `src/core/chat_engine.py:272`、`config.yaml` | fake 超时成功/失败测试 | 通过 | 重试次数和最终失败均已覆盖。 |
| G2 | 脱敏 JSON 日志 | `src/core/logging_manager.py:22` | 配置、日志、集成测试 | 通过 | JSONL 和嵌套敏感字段脱敏已测试；异步缺口计入 A3。 |
| G3 | 统一 env/YAML 配置 | `src/core/config_manager.py:76`、`src/main.py:77` | 配置及集成测试 | 通过 | 统一入口和环境变量覆盖已测试。 |
| H1 | Web/TUI 统一 UI 协议 | `src/interface/ui_protocol.py:9` | 后期接口及 TUI 测试 | 通过 | 仅按要求验收接口预留。 |
| H2 | 多模型并行对比 stub | `src/core/model_compare.py:17`、`src/models/schemas.py:119` | `tests/test_model_compare_stub.py` | 通过 | mock-only gather、结果结构和失败隔离完整；不代表真实 API。 |
| H3 | 多模态协议 | `src/interface/multimodal_protocol.py:9` | 后期接口测试 | 通过 | 仅验收接口和数据结构预留。 |
| H4 | 音频协议 | `src/interface/audio_protocol.py:9` | 后期接口测试 | 通过 | 仅验收语音转文字/文字转语音接口预留。 |
| H5 | Tool/Agent 协议 | `src/interface/tool_protocol.py:9` | 后期接口测试 | 通过 | 仅验收安全接口和注册表，不声称具备执行能力。 |

## 独立核验表

| 核验领域 | 结果 | 证据或限制 |
|---|---|---|
| 架构 | 通过 | core 依赖抽象而非 UI；TUI 不导入具体存储后端。 |
| 存储架构 | 部分通过 | 接口、工厂和三种实现存在；SQLite/File 本地已测，真实 MySQL 阻塞。 |
| 模型与实体 | 通过 | 必需字段位于 `src/models/schemas.py:39-106`，存储模式体现实体关系。 |
| 目录与模块职责 | 通过 | core、models、storage、interface、ui 边界存在且冒烟导入成功。 |
| 依赖 | 通过 | uv Python 3.12.13；三个 LangChain 包版本与需求完全一致。 |
| TUI 与运行可用性 | 部分通过 | 冒烟和大量 TUI 逻辑测试通过；本轮未执行人工交互验收。 |
| 安全 | 通过 | `.env` 被忽略且未跟踪，脱敏测试通过，模型 JSON 不持久化密钥原文。 |
| 教学要求 | 部分通过 | 有中文文档和注释；统一的 3W1H/逐步确认证据不足。 |
| README/矩阵准确性 | 部分通过 | H 类预留描述准确；A3 状态存在夸大。 |

## 自动化测试和运行结果

| 命令 | 退出码 | 结果 |
|---|---:|---|
| `uv run python -m src.main --smoke` | 0 | 冒烟检查通过。 |
| `uv run ruff check .` | 0 | 全部检查通过。 |
| `uv run pytest -q` | 0 | 168 项通过、1 项跳过、0 项失败。 |
| `git status --ignored` | 0 | 已记录基线改动和忽略的运行时文件。 |
| `git status --short --branch` | 0 | 基线最初恰有 3 个修改文件。 |

本轮未调用真实 API，也未连接真实 MySQL；真实 MySQL 测试是唯一跳过项。未在
用户正式数据中创建任何验收记录。

## 覆盖缺口、需求歧义、环境阻塞和残余风险

- 未验证真实 LLM 流式输出、身份认证、限流或提供商 Token 元数据，属于环境阻塞。
- 未验证真实 MySQL 建表、CRUD、事务和级联行为，属于环境阻塞。
- 未执行人工终端渲染和交互可用性验收。
- 缺少证明日志文件 IO 离开事件循环线程的专门测试。
- H2 一处写明“基础功能完成后必须实现”，而 H 类标题称当前阶段只定义接口。
  仓库已实现 mock/stub 并发服务、数据结构、失败隔离和测试；按本轮 H2 专项规则
  已足够，因此该歧义不改变本轮结论。
- 基线用户改动涉及模型密钥迁移和锁文件索引；测试包含这些改动，但本轮未将其
  视为验收生成的修改。

## 整改建议与复验清单

1. P2：将结构化日志写入移出事件循环，并增加异步边界测试。
2. P2：对一次性 MySQL 实例运行现有可选集成测试，必要时扩展为完整后端契约测试。
3. P3：修复后更新需求追踪矩阵，分别披露代码、测试和运行证据，并纠正 A3。
4. P3：为后续教学步骤定义可审计的 3W1H 和确认记录标准。
5. 重新执行 smoke、Ruff 和 pytest，要求零失败并审查所有跳过项。
6. 在隔离数据和 mock 模式下完成人工 TUI 复验；只有在明确提供测试凭据和环境时，
   才执行真实提供商及 MySQL 验证。
