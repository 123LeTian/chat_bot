# Step 08 Prompt - Future Extension Interfaces H1-H5

## User Request

Step 7 已完成人工确认，继续执行 Step 8，不进入 Step 9。

当前 Git 状态：

- 当前分支：master
- 工作区干净
- Step 0-Step 7 均已完成
- Step 7 主提交：`302aba5e9ce6df3b91d11da9e9061f20e25acf2d`
- Step 7 tag：`step07-search-export-logging`
- Step 7 Git history 元数据补充提交：`b3a1748bdc42bab869b9e6939b9555ca4a1cc48c`
- 当前 HEAD：`b3a1748 docs: record step07 git history metadata`
- `.env`、`data/`、`logs`、数据库文件未被 Git 跟踪

安全要求：

1. 不要读取或打印 `.env` 的完整内容。
2. 不要把 `API_KEY` 写入日志、README、project_records、测试输出或 Git。
3. 不要提交 `.env`。
4. 默认 pytest 必须使用 mock/fake 模式，不允许默认调用真实 API。
5. 不要引入图像识别、语音识别、Web 框架、大型 Agent 框架等额外依赖。
6. Tool
   Calling 预留接口不能默认注册危险工具，例如执行 shell、删除文件、读取敏感路径、读取
   `.env`。

重要执行要求：

- 不要重新 `git init`。
- 不要重做 Step 0-Step 7。
- 不要进入 Step 9。
- 当前仓库根目录就是 langchain-chat 项目根目录。
- Step 8 只实现 H1-H5 后期功能预留接口和 H2 多模型并行对比 stub。
- H1/H3/H4/H5 只做接口预留，不要写成完整实现。
- H2 必须完成接口、数据结构、mock/stub 服务和测试，但默认不调用真实多模型 API。
- 不要提交 `.env`、`data`、`logs`、数据库文件。
- 如果 Step 8 主提交后又出现 `step08_git_history.md`
  需要补充提交的情况，可以追加纯记录提交，必须说明原因，并保持工作区干净。

本阶段目标：

1. 完成 H1 WebUI 接口预留。
2. 完成 H2 多模型并行对比接口、数据结构、mock/stub 服务和测试。
3. 完成 H3 图文上传接口预留。
4. 完成 H4 语音输入/输出接口预留。
5. 完成 H5 Tool Calling 接口预留。
6. 保持这些功能不影响当前 TUI 主流程。
7. 更新需求追踪矩阵。

必须创建或更新：

- `src/interface/ui_protocol.py`
- `src/interface/compare_protocol.py`
- `src/interface/multimodal_protocol.py`
- `src/interface/audio_protocol.py`
- `src/interface/tool_protocol.py`
- `src/core/model_compare.py`
- `tests/test_future_interfaces.py`
- `tests/test_model_compare_stub.py`
- `docs/future_extensions.md`

H1 WebUI 接口：

- 定义 `UIProtocol`。
- TUI 已实现该协议。
- `docs/future_extensions.md` 说明未来 WebUI 如何接入。
- 当前不实现 WebUI 页面，不引入 Web 框架。

H2 多模型并行对比：

- 必须实现
  `ModelCompareRequest`、`ModelCompareResult`、`ModelCompareService`、`compare_models`
  async 方法。
- mock 模式下可同时对多个 `model_name` 生成对比结果。
- 返回字段至少包含 prompt、model_name、output、prompt_tokens、completion_tokens、latency_ms、error。
- 必须使用 `asyncio.gather` 或等价方式体现并行设计。
- 默认不调用真实 API。
- 测试必须验证多个模型返回多个结果。
- 测试必须验证单个模型失败不影响其他模型结果。
- 文档必须明确 H2 当前是 mock/stub 对比，不是默认真实多模型 API 并发调用。

H3 图文上传：

- 定义 `MultimodalInputProcessor Protocol`。
- 定义 image/file 输入数据结构。
- 当前实现 NotImplemented stub，并写清楚原因。
- 不引入图片识别或 OCR 依赖。

H4 语音输入/输出：

- 定义 `SpeechToTextProtocol`。
- 定义 `TextToSpeechProtocol`。
- 当前实现 NotImplemented stub，并写清楚原因。
- 不引入语音识别依赖。

H5 Tool Calling：

- 定义 `ToolProtocol`。
- 定义 `ToolRegistry`。
- 定义 `ToolCallRequest` / `ToolCallResult`。
- 当前只实现注册、列出工具的基础结构，不接入真实外部工具。
- 不实现危险工具，例如执行 shell、删除文件、读取敏感路径。

文档、测试、记录和 Git 要求：

- `docs/future_extensions.md`
  必须说明每个预留功能的目标、当前完成程度、未来实现步骤、与现有 core/ui/storage 的关系、为什么当前不实现完整功能。
- 测试覆盖所有 Protocol 可 import、stub 调用返回明确 NotImplemented 或受控结果、H2
  mock 并行对比可用、单模型失败隔离、ToolRegistry 可注册和列出工具、不调用真实 API。
- 保存 Prompt、session log、quality output，更新需求追踪矩阵。
- 执行 smoke、ruff、pytest。
- `git add .`
- `git commit -m "feat: reserve future extension interfaces"`
- `git tag step08-future-interfaces`
- 写 `project_records/git_history/step08_git_history.md`

完成后输出摘要、测试结果、commit hash、tag、已知风险，并提示：“请人工确认后再发送 Step 9
Prompt”。
