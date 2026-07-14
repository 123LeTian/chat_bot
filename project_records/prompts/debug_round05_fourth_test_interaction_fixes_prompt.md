# Debug Round 05：第四次人工测试问题逐项修复 Prompt

## 任务背景

第四次人工测试后仍发现若干真实运行问题。请在当前仓库中逐项修复本 Prompt 列出的全部问题，提高 TUI 的反馈可见性、错误恢复体验、mock 行为准确性，以及自定义模型的真实可用性。

本轮必须完成真实运行时代码修改、回归测试、质量检查和项目记录，不能只写方案、改 Prompt、README、注释或测试。此前已经发生过“Prompt 明确写了，但运行时代码没有改变”的情况，因此本轮以实际代码路径、可复现测试和最终人工操作结果为唯一准据。禁止通过删除、放宽、跳过断言或把旧错误行为写进测试来制造通过。

原始问题来源：`C:/Users/liuzihao/Desktop/debug04之后的问题.txt`。

参考 Prompt：`project_records/prompts/step08_future_interfaces_prompt.md`。只参考其中的安全约束、执行纪律、记录方式和验收结构；不要重做 Step
08，也不要进入新的产品阶段。

## 开始前必须完成

1. 确认当前目录就是项目根目录，不要重新 `git init`。
2. 先执行并记录：`git status --short`、`git branch --show-current`、`git log -5 --oneline --decorate`。
3. 当前已知工作区状态：`uv.lock`
   存在用户未提交修改，必须原样保留。除非本轮确实改变依赖，否则不得修改、暂存或提交
   `uv.lock`。
4. 阅读并理解下列文件及其直接调用链后再修改：
   - `src/ui/tui/app.py`
   - `src/ui/tui/router.py`
   - `src/ui/tui/screens.py`
   - `src/ui/tui/chat_view.py`
   - `src/core/chat_engine.py`
   - `src/core/model_manager.py`
   - `src/core/config_manager.py`
   - `src/models/schemas.py`
   - `src/main.py`
   - `tests/test_tui_logic.py`
   - `tests/test_chat_engine.py`
   - `tests/test_model_manager.py`
   - `tests/test_config_logging.py`
   - `tests/test_integration_flow.py`
5. 全文搜索以下旧行为并列出实际命中位置：`Mock(`、`历史消息数`、`API Base URL（可空）`、`API Key 环境变量名（可空）`、`无效选项`、`已创建会话`、`switch_model`、`test_connection`。不能只修改第一个命中点。
6. 建立 A-D 逐项检查表。每一项必须对应真实实现改动和至少一个能在旧实现上失败、在新实现上通过的测试。

## 安全与范围约束

1. 不要读取、打印或记录现有 `.env` 的完整内容；不得把任何真实 API
   Key 输出到终端记录、日志、测试快照、README、docs、`project_records` 或 Git。
2. `.env`
   是本地敏感运行时文件：允许本轮代码在用户明确输入密钥后安全更新它，但绝对不得暂存或提交
   `.env`。
3. 自动化测试必须使用临时目录中的测试 `.env` 和 fake/mock 客户端，不得修改项目真实
   `.env`，不得访问真实网络或调用真实模型 API。
4. 默认应用和 pytest 必须保持无 Key 可运行；`mock-chat` 不得访问网络。
5. 不要提交 `data/`、`logs/`、数据库文件、临时 `.env`、缓存或其他运行时产物。
6. 不新增 Web、图像、语音、大型 Agent 等依赖；不进行与本轮无关的大规模重构。
7. 不要覆盖或清理用户已有修改；禁止使用 `git reset --hard`、`git checkout --`
   等破坏性命令。
8. 不执行笼统的 `git add .`。只暂存本轮明确修改的文件，并显式排除 `uv.lock`、`.env`
   和运行时数据。

## A. 反馈必须与“下一次重绘的页面”一起显示

### A1. 统一一次性 feedback/flash 生命周期

所有会立即进入或重绘下一页的成功、错误和警告反馈，顺序统一为：

1. 完成操作或识别错误；
2. 保存一次性 feedback 状态，不在即将被清除的旧页面尾部打印；
3. 调用 `self.screen.begin_screen()`；
4. 输出 feedback；
5. 紧接着输出下一页的 72 字符主分隔线、标题、正文和输入提示；
6. 消费 feedback，后续重绘不得重复出现。

也就是用户必须在同一屏同时看到反馈和接下来的可操作页面。不得出现以下任一行为：

- 先画新页面，再把反馈夹在标题或正文中；
- 在旧页面底部打印反馈，下一次 `begin_screen()` 立即清掉；
- 同一个反馈永久保留、重复显示；
- 为显示错误而只在旧页面上不断追加错误行、不重绘页面；
- 先重绘页面，然后把错误输出在输入提示之后。

应优先提取一个职责清晰的小型统一机制，例如 pending
feedback/flash 数据结构，至少能区分 success、error、warning，渲染时复用现有
`build_success_panel` / `build_error_panel`
或一致的警告样式。不要在每个循环里继续散落互不一致的临时变量和打印顺序。

### A2. 新建会话反馈的精确顺序

首次进入新建会话的聊天页必须呈现：

```text
✅ 已创建会话：未命名会话
========================================================================
  💬 Chat: 未命名会话 (mock-chat | <预设名称>)
========================================================================
------------------------------------------------------------------------
  ▶ 输入消息，或输入 /help 查看命令：
```

核心顺序必须是“创建成功反馈在聊天页主分隔线和标题之前”。当前实现中先渲染聊天标题、后输出创建成功反馈的顺序必须修正。

进入已有会话时不得错误显示“已创建会话”。聊天中已有消息应继续正常恢复；反馈只能出现一次，不能在每轮消息后再次出现。

测试必须断言：

- `begin_screen()` 的页面生命周期调用正确；
- `output.index("✅ 已创建会话：未命名会话") < output.index("💬 Chat: 未命名会话")`；
- 反馈和标题之间没有上一页面残留；
- 已有会话不出现创建反馈；
- 新会话进入下一轮输入时反馈不重复。

### A3. 覆盖所有菜单和子流程，不只修主菜单

全文检查主菜单、模型选择、预设选择、历史、搜索、模型管理、预设管理、用户管理、登录及聊天命令页。凡是“输入无效后留在当前页”或“操作成功后回到列表/聊天/登录页”的路径，都必须遵循 A1。

至少覆盖：

- 主菜单无效选项；
- 新建聊天的模型/预设无效选择；
- 历史和搜索的无效命令、无效序号及分页边界；
- 模型管理无效操作、无效序号、CRUD/设默认/连接测试反馈；
- 预设管理无效操作及 CRUD 反馈；
- 用户管理无效操作及切换/创建/删除反馈；
- 聊天内会触发页面重绘的 `/model`、`/preset`、`/rename` 等结果。

不要仅凭反馈字符串存在来验收；测试必须检查 feedback 位于下一页主分隔线之前、只出现一次，并检查随后仍出现可输入的完整页面。

## B. 无效输入后“反馈一次，再重绘当前页面”

### B1. 主菜单的精确行为

主菜单收到不是 `1-7` 或 `q` 的输入后，下一屏必须从以下顺序开始：

```text
❌ 错误：无效选项，请输入 1-7 或 q
========================================================================
  ☰ 主菜单（当前用户：<用户名>）
------------------------------------------------------------------------
  ...完整菜单...
------------------------------------------------------------------------
  ▸ 请选择功能 (1-7, q)：
```

当前“先渲染主菜单 → 输入错误 → 在旧页尾部打印错误 → continue
→ 清屏”的路径必须改成一次性 feedback 传入下一次重绘。

一次无效输入只产生一条错误反馈。重绘后若用户输入有效选项，旧错误必须消失，不得持续显示。连续两次输入错误时，每次各显示一屏“一个错误 + 一个完整菜单”，不得在同一页面累积两条错误，也不得只反复追加错误而不刷新。

### B2. 其他循环页面保持相同恢复语义

所有带 `while`
输入循环的页面都执行同一规则：无效输入 → 保存错误反馈 → 清屏 → 错误反馈 → 完整重绘当前页 → 重新输入。错误原因应保留具体性，不要全部退化成“无效选项”。

对于需要两阶段输入的功能（例如先选操作再选序号），无效第二阶段输入后应回到完整、可理解的所属页面；不能停留在失去上下文的孤立 prompt。

测试至少覆盖主菜单连续无效/随后有效、模型选择、预设选择和模型管理。使用 fake
screen/input 断言每轮 `begin_screen()`
次数、每屏错误数量、关键输出顺序及最终动作确实执行。

## C. `mock-chat` 必须是真正的本地固定 mock

### C1. 固定回复内容

系统内置 `mock-chat` 必须完全本地运行，不要求 API Key，不创建
`ChatOpenAI`，不访问网络。对任意用户消息，其 AI 回复固定为：

```text
本地 mock 模型，用于无 API Key 的教学和测试。
```

不得再拼接用户输入、模型名、历史消息数，不得再输出类似：

```text
Mock(mock-chat) 回复：你好；历史消息数 1。
```

流式接口可以把固定文本拆成 chunk，但最终拼接结果必须与上面的固定句子完全一致。

### C2. mock token 必须始终为 0

因为 `mock-chat` 没有调用真实模型，本轮与累计 token 都必须保持 0：

```text
本轮 token：提示词 0 / 生成 0  累计 token：提示词 0 / 生成 0
```

不能再对 mock 的 prompt 或固定回复调用 `estimate_tokens()`
后写入非零值。应在明确的模型类型/运行模式分支中返回零用量，不要依靠模型名称字符串的宽泛
`startswith("mock")` 猜测用户自定义模型。

要求同时保证：

- `ChatStreamEvent.done.token_stats` 对内置 `mock-chat` 为 0/0；
- 保存到 AI `Message` 的 token 为 0/0；
- `Session.total_prompt_tokens` / `total_completion_tokens` 不因 mock 对话增加；
- 页面显示的本轮与累计 token 为 0/0；
- 多轮 mock 对话后累计仍为 0/0；
- 真实模型若返回 usage，仍保存真实 usage；真实模型拿不到 usage 时可沿用受控估算逻辑，不能被 mock 修复误伤。

### C3. 更新所有冲突的旧测试和文档

现有测试中凡是期待 `Mock(mock-chat)`、期待 mock token 大于 0、或期待 mock
token 随文本变化的断言，都必须改为新产品语义，并补充跨 ChatEngine、TUI、持久化集成链路的回归测试。`estimate_tokens()`
本身可继续为真实响应缺少 usage 时服务，其独立测试不必删除。

Step 08 的 H2 `model_compare`
mock/stub 是独立未来接口，不要无依据地改变它的契约；只有当它明确复用了内置 `mock-chat`
产品语义时才同步，并说明原因。

## D. 自定义模型必须完整配置、持久化并真正连接

### D1. 新增时 URL、密钥环境变量名和密钥值均为必填

新增自定义模型时，以下字段不能为空或只含空白：

- 显示名称；
- 实际模型名称；
- API Base URL；
- API Key 环境变量名；
- 该环境变量对应的 API Key 值。

页面不得再显示 `API Base URL（可空）` 或 `API Key 环境变量名（可空）`。建议提示：

```text
  ▸ API Base URL（必填）：
  ▸ API Key 环境变量名（必填，如 DEEPSEEK_API_KEY）：
  ▸ API Key（必填，输入不回显）：
```

描述可以为空。API Base URL 必须进行基本 URL 校验，只接受 `http://` 或 `https://`
且包含有效主机；环境变量名必须符合
`^[A-Za-z_][A-Za-z0-9_]*$`。密钥输入必须使用隐藏输入能力，不得明文回显。

任一必填项无效时：不得创建半成品模型，不得写入
`.env`，显示具体错误并按 A/B 规则重绘新增页或模型管理页供用户重试。

### D2. API Key 必须安全写入项目 `.env`

创建成功时，必须把用户输入的 API Key 以其指定环境变量名真正写入项目根目录 `.env`，例如：

```dotenv
DEEPSEEK_API_KEY=<用户输入的密钥>
```

同时，模型定义中只保存
`api_key_env_name="DEEPSEEK_API_KEY"`，绝不能保存真实 key。实现必须满足：

- `.env`
  不存在时安全创建；存在时只更新指定键，保留其他键和注释，不整体重写或破坏无关配置；
- 同名键已存在时，明确提示用户选择覆盖或取消，不能静默覆盖；
- 写入采用临时文件 + 原子替换或等价的安全方法；失败时不得留下损坏/半写文件；
- 成功写入后同步更新当前进程的 `os.environ[env_name]`，使本次运行无需重启即可连接；
- 禁止把 key 值传给普通日志、异常文本或输出组件；对可能含 key 的异常做脱敏；
- `.env` 继续由 `.gitignore` 排除，Git 检查必须证明它未暂存。

不要复用当前 `ConfigManager.SENSITIVE_ENV_KEYS`
的固定白名单来误判用户自定义变量名不可读取。需要提供一个受控的、按模型记录中的
`api_key_env_name` 精确取值的路径，同时不打印整个 `.env`。

### D3. 编辑模型时保持完整、安全的密钥语义

编辑自定义模型时，API Base URL 和 API Key 环境变量名仍不得被清空。密钥操作必须明确支持：

- 保留现有环境变量名和密钥；
- 更换环境变量名并输入新密钥；
- 为当前环境变量安全覆盖新密钥；
- 取消编辑时模型定义和 `.env` 均不变化。

不允许 `CLEAR` 把必填的环境变量名清空。不得显示或预填真实密钥。模型定义与 `.env`
的更新要避免一边成功、一边失败造成不一致；至少应先完成全部校验，并在写入失败时不提交模型定义变更。

删除自定义模型默认只删除模型定义，不擅自删除 `.env`
中可能被其他模型或外部程序共用的变量；页面应说明密钥变量仍保留。若实现密钥清理，必须先检查引用并单独明确确认，不能默认执行。

### D4. 自定义模型选择后必须构造真实客户端

当前聊天不能只执行 `ChatEngine.switch_model(name)` 改显示名称，而底层继续沿用旧 `_model`
或 mock 配置。必须建立唯一、可测试的模型解析/构造链路：

1. 根据所选 `model_name`/模型 id 从 `ModelManager` 取得完整 `ModelDefinition`；
2. 内置 `mock-chat` 构造本地 `MockChatModel`，强制 mock 模式；
3. 自定义模型读取其 `api_base_url`、`api_key_env_name` 及对应环境变量值；
4. 缺少任何配置时抛出清晰、脱敏的受控错误，不得偷偷回退 mock；
5. 配置完整时用真实模型名、Base URL、API Key、timeout、retry、streaming 参数构造
   `ChatOpenAI`（或项目现有等价客户端）；
6. 切换模型、新建聊天、恢复已有自定义模型会话，都走同一链路并真正替换底层客户端；
7. 页面标题所示模型必须与实际调用客户端一致。

不得仅仅把全局 `API_KEY` / `API_BASE_URL` 填入
`ChatEngineConfig`；不同自定义模型必须按各自定义解析。也不得通过“名称不是 mock-chat 就是假装连接成功”的逻辑绕过。

### D5. “测试连接”必须测试同一真实构造链路

自定义模型的连接测试必须使用与聊天相同的模型解析和客户端构造逻辑，并执行一个最小、低输出的实际调用；真实运行时只有收到有效响应才显示：

```text
✅ 模型连接测试成功
```

HTTP 错误、鉴权失败、超时、DNS/连接失败、响应格式错误都必须显示脱敏后的失败反馈，绝不能误报成功。内置
`mock-chat` 的连接测试只验证本地路径，不访问网络。

自动化测试中必须注入 fake
client/factory，验证 URL、模型名和“已取得密钥”被正确传入，但断言和失败信息中不得包含密钥明文。测试不得访问网络。

### D6. 事务顺序和用户可恢复性

推荐新增顺序：收集全部字段（密钥隐藏输入）→ 全部校验 → 处理 `.env` 同名键确认 → 安全写
`.env`
并更新当前进程环境 → 持久化无密钥的模型定义 → 使用统一构造链路进行连接测试（可让用户选择立即测试）。

如果模型定义持久化失败，应尽力恢复本轮对 `.env`
指定键的变更，或采用先写临时结果、全部成功后统一替换的事务式设计。任何失败都要给出可操作的提示，不能留下页面卡死或半创建模型。

## E. 必须增加的测试

不得只补一个大而模糊的测试。至少覆盖以下独立场景：

1. 新会话成功反馈位于聊天主分隔线/标题之前，且只出现一次。
2. 已有会话不出现“已创建会话”。
3. 主菜单一次无效输入后，下一屏为“一条错误 + 完整主菜单”；随后有效输入不再显示旧错误。
4. 主菜单连续两次无效输入不累积错误，每次都完整重绘。
5. 模型选择、预设选择和模型管理无效输入遵循同样顺序。
6. `MockChatModel` 对不同输入、多轮历史始终返回固定文案，且不调用网络客户端。
7. mock 的 done event、消息、会话累计和 TUI 显示均为 0/0；多轮后仍为 0/0。
8. 真实/fake 模型的 usage 不被强制清零。
9. 新增模型拒绝空 URL、空环境变量名、空 key、非法 URL、非法环境变量名，且失败时模型文件和临时
   `.env` 不变。
10. 在临时 `.env` 中新增键时保留原有注释和其他键；同名键覆盖必须确认；取消不改变文件。
11. 模型定义持久化内容不包含 key，只包含环境变量名；所有 captured
    output/log 不包含测试密钥。
12. 编辑模型可保留或更新密钥，但不能清空 URL/环境变量名；取消时无变化。
13. 自定义模型选择后 factory 收到正确 model name、base
    URL 和非空 secret，并替换旧 mock 客户端。
14. 自定义模型缺少环境变量时明确失败且不回退 mock。
15. 自定义模型连接测试的成功、鉴权失败、超时路径；成功只在 fake 调用返回有效响应后产生。
16. 恢复一个历史自定义模型会话时仍构造对应客户端。

所有 `.env` 测试必须使用 `tmp_path`
和明显的假密钥；即使是假密钥，也不要把完整值写进项目记录或终端摘要。

## F. 实现纪律与静态复核

1. 优先复用/提取统一 feedback、模型解析、客户端 factory 和安全 dotenv 更新 helper，避免 TUI、连接测试、聊天各自实现不同逻辑。
2. 依赖注入必须保留，便于测试在无网络条件下验证真实调用意图。
3. `mock_mode`
   应表达当前所选模型的实际类型，不能因全局默认值为 true 而让所有自定义模型继续走 mock，也不能因存在任意 key 就让内置 mock 走真实 API。
4. 切换模型时清除或重建旧客户端缓存；不要让标题、`model_name`、config 和 `_model`
   状态互相矛盾。
5. 真实模型 token 优先读取响应 usage
   metadata；不能因本轮 mock 清零而删除真实模型 token 能力。
6. 全文复核旧运行时文案：内置 mock 不再输出 `Mock(` /
   `历史消息数`，新增模型页不再出现 URL/密钥变量名“可空”。文档中的历史记录可以保留，但当前用户文档与验收矩阵必须反映新行为。
7. 不要无理由修改 Step 08 H2 stub、未来 Protocol 或存储契约。

## 必须修改或检查的文件

预计至少涉及：

- `src/ui/tui/app.py`
- `src/ui/tui/screens.py`（如统一反馈渲染需要）
- `src/core/chat_engine.py`
- `src/core/model_manager.py`
- `src/core/config_manager.py`（如安全 dotenv 服务放在配置层）
- `src/models/schemas.py`（仅在模型定义校验确有必要时）
- `src/main.py`（如需把 manager/factory 正确注入 engine）
- `tests/test_tui_logic.py`
- `tests/test_chat_engine.py`
- `tests/test_model_manager.py`
- `tests/test_config_logging.py`
- `tests/test_integration_flow.py`
- `docs/requirements_traceability_matrix.md`

可以创建职责单一的新模块（例如安全 dotenv 更新器或模型客户端 factory），但必须说明原因并增加直接测试。不得为了显得改动充分而触碰无关文件。

## 自动化验收

先运行定向测试，再运行全量检查：

1. `python -m pytest tests/test_tui_logic.py tests/test_chat_engine.py tests/test_model_manager.py tests/test_config_logging.py tests/test_integration_flow.py -q`
2. `python -m ruff check .`
3. `python -m pytest -q`

若项目实际使用 `.venv` 或 `uv run`，可用等价命令，但不得让依赖同步覆盖用户的 `uv.lock`
修改。测试必须完全离线。

完成后进行一次静态与运行链路核对：

- 新会话反馈在聊天标题之前且只出现一次；
- 主菜单及其他循环页无效输入后为“反馈 → 完整页面”，不累积错误；
- mock 固定回复精确一致；
- mock 的事件、消息、会话和页面 token 均为 0；
- URL、环境变量名和 key 均为必填并有校验；
- key 隐藏输入，不进入模型 JSON、输出、日志或 Git；
- 临时测试证明 dotenv 更新保留无关行且支持确认覆盖；
- 新建、切换、恢复自定义模型会话均创建正确真实客户端；
- 连接测试与聊天复用同一 factory，失败不误报成功；
- 内置 mock 和所有自动化测试均不访问网络；
- `uv.lock` 未被本轮修改、暂存或提交；
- `.env`、`data/`、`logs/`、数据库文件未被暂存。

## 记录要求

创建或更新：

- `project_records/prompts/debug_round05_fourth_test_interaction_fixes_prompt.md`（保存本 Prompt）
- `project_records/session_logs/debug_round05_fourth_test_interaction_fixes_log.md`
- `project_records/command_outputs/debug_round05_fourth_test_interaction_fixes_quality_output.md`
- `docs/requirements_traceability_matrix.md`

记录必须来自真实执行，不得预先伪造通过。quality
output 至少包含定向 pytest、ruff、全量 pytest 的命令、退出码和摘要；不得包含任何 key 或
`.env` 内容。

## Git 要求

全部实现和测试真实通过后：

1. 再次检查 `git diff`、`git diff --cached` 和
   `git status --short`，区分本轮改动与用户已有 `uv.lock` 修改。
2. 只暂存本轮文件，不暂存 `uv.lock`、`.env` 或运行时数据。
3. 主提交信息：`fix: complete debug round05 interaction and model flows`
4. 创建 tag：`debug-round05-fourth-test-fixes`
5. 主提交后写
   `project_records/git_history/debug_round05_fourth_test_interaction_fixes_git_history.md`。
6. 若 Git
   history 文件需要追加纯记录提交，可以执行，但必须说明原因；tag 指向包含实际实现的主提交，并报告主提交与记录提交两个 hash。
7. 最终工作区允许保留用户原有 `uv.lock` 未提交修改；除此之外应干净。项目 `.env`
   即使被本轮人工运行更新，也必须保持 untracked/ignored 且未暂存。

## 完成定义与最终回复

只有同时满足以下条件才能宣布完成：

- A-D 每项均有真实运行时代码修改，不是只改文档或测试；
- E 中每个关键场景都有能约束行为的有效测试；
- 定向 pytest、ruff、全量 pytest 全部通过；
- 需求追踪和三类项目记录完整；
- 没有泄露或提交密钥、`.env`、运行时数据及用户的 `uv.lock`；
- 主提交和 tag 创建成功。

最终回复必须给出：

1. 按 A/B/C/D 分组的逐项实现摘要，明确说明改了哪条运行链路；
2. 修改的关键文件及职责；
3. 定向测试、ruff、全量 pytest 的真实命令和结果；
4. 证明旧实现已经改变的关键测试名称或行为证据；
5. 主 commit hash、记录 commit hash（如有）和 tag；
6. 最终 `git status --short`，明确 `uv.lock` 是用户原有未提交修改，`.env` 未提交；
7. 已知风险，以及仍需人工验证的真实供应商连接和动态终端表现。

最后提示：`请人工执行第五次 TUI 测试，逐项核对 Debug Round 05 验收清单；真实 API 连接测试请使用你自己的本地 .env，确认终端和日志均未泄露密钥。`
