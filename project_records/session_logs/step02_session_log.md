# Step 02 Session Log

## 本阶段目标

Step 2 目标是实现 Pydantic 数据模型与存储接口契约，不进入 Step
3，不实现 SQLite/MySQL/File 具体后端。

## 完成内容

- 保存本阶段 Prompt 到
  `project_records/prompts/step02_models_storage_contract_prompt.md`。
- 新增 `src/models/schemas.py`：
  - `User`
  - `Session`
  - `Message`
  - `Preset`
  - `UserConfig`
  - `TokenStats`
  - H2-H5 预留 DTO：`ModelCompareRequest`、`ModelCompareResult`、`MultimodalInput`、`AudioInput`、`ToolCallRequest`、`ToolCallResult`
- 新增 `src/storage/base.py`：
  - 定义 `StorageBackend` 抽象异步接口。
  - 覆盖用户、预设、会话、消息、统计、配置、生命周期方法。
- 新增 `src/storage/factory.py`：
  - 定义 `StorageFactory` 接口骨架。
  - 仅识别 `sqlite/mysql/file` 类型，并明确抛出 `NotImplementedError`，具体后端留到 Step
    3。
- 更新 `src/models/__init__.py` 和 `src/storage/__init__.py`。
- 新增 `tests/test_schemas.py`。
- 新增 `tests/test_storage_contract.py`。
- 更新 `docs/requirements_traceability_matrix.md`，标注 Step
  2 已测试的数据模型与存储契约范围。

## 关键设计决策

- `id` 使用字符串形式 UUID，默认通过 `uuid4`
  生成，便于跨 SQLite/MySQL/File 存储后端统一处理。
- 时间字段使用带时区的 UTC `datetime`，减少本地时区差异。
- `Message.role` 使用 `Literal["human", "ai", "system"]` 限制合法角色。
- token 字段使用非负整数校验。
- username、content、name 等关键文本字段进行基础非空/长度校验。
- H1-H5 中本阶段只实现 H2-H5 的 DTO 形状，明确标注为预留结构，不实现真实服务。
- `StorageBackend` 所有方法均为 `async def`，保证后续存储实现遵循全链路异步设计。

## 命令输出摘要

| 命令                                | 结果                                 | 说明                                                  |
| ----------------------------------- | ------------------------------------ | ----------------------------------------------------- |
| `uv run python -m src.main --smoke` | 首次失败，重试成功                   | 默认镜像 TLS 失败；设置官方 PyPI 索引后通过。         |
| `uv run ruff check .`               | 首次发现 import 排序问题，修复后通过 | 使用 `ruff check . --fix` 修复 2 个 import 排序问题。 |
| `uv run pytest -q`                  | 通过                                 | 18 个测试全部通过。                                   |

## 失败与修复

1. 原样 `uv run` 命令失败：
   - 原因：默认镜像 `https://pypi.tuna.tsinghua.edu.cn/simple/` TLS 握手失败。
   - 修复：设置 `$env:UV_DEFAULT_INDEX='https://pypi.org/simple'` 后重试。
   - 结果：命令可正常运行。

2. ruff import 排序失败：
   - 原因：新增 Python 文件 import block 未按 ruff/isort 规则排序。
   - 修复：执行 `uv run ruff check . --fix`。
   - 结果：最终 `All checks passed!`。

## 未实现内容

- 未实现 SQLite/MySQL/File 后端。
- 未引入 ORM。
- 未实现用户管理、会话管理、预设管理业务逻辑。
- 未实现 ChatEngine、LangChain Memory 或 TUI。
- 未连接真实 API。
- 未进入 Step 3。

## 下一阶段计划

等待人工确认后，Step 3 将实现 SQLite/File/MySQL 存储后端与 `init_db`。

## 3W1H 说明

| 框架 | 说明                                                                                  |
| ---- | ------------------------------------------------------------------------------------- |
| What | 本阶段定义核心数据实体、H2-H5 预留 DTO、异步存储抽象接口和工厂骨架。                  |
| Why  | 先固定数据契约和存储接口，后续后端、业务层和 UI 才能围绕同一模型协作，减少返工。      |
| Who  | 面向后续存储实现者、业务层实现者、测试编写者和学习 Pydantic/抽象接口的读者。          |
| How  | 使用 Pydantic 做字段校验和序列化，用 ABC 定义异步存储接口，用测试验证模型和接口契约。 |

## 矩阵状态修正记录

人工确认后发现 `docs/requirements_traceability_matrix.md` 中部分完整业务功能被标记为
`Tested`，容易造成“模型/契约已测试”等同于“完整功能已测试”的误解。本次只做最小文档修正：

- A-G 中尚未完整实现的业务功能统一保持 `Planned`。
- H2-H5 当前只提供 DTO/接口基础，因此标记为 `Interface Planned`。
- 删除完整业务功能的 `Tested`/`Verified` 状态表达。
- 在 Notes 中明确写入：`Step 2 only provides data model / contract foundation; full feature will be implemented in later steps.`
- 未修改任何 `src` 业务代码。
- 未进入 Step 3。

本次修正后重新执行 smoke、ruff、pytest，最终均通过。
