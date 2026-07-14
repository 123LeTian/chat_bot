# Debug Round 07 会话记录

日期：2026-07-12。基线：`master` / `4b09bba`。

开始前确认存在用户未提交修改：`src/core/model_manager.py`、`tests/test_model_manager.py`、`uv.lock`。前两项是全局 API
Key 迁移逻辑及测试，本轮在其上协同开发且未回退；`uv.lock` 未修改、未暂存。

## A-H 检查表

| 项  | 根因与实现证据                                                                                                                                                           | 回归/人工验收                                                                                                               |
| --- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | --------------------------------------------------------------------------------------------------------------------------- |
| A   | `chat_view.render_chat_stream` 原先仅启动静态 Live，空 chunk 也提前结束。现使用 400ms 点数循环，首个非空文本后取消并 await，异常/取消由 `finally` 清理，空响应受控失败。 | 流生命周期测试；运行 mock 延迟流，确认 thinking 循环、回答前消失且无 pending task。                                         |
| B   | `switch_chat_model` 原先先发布 engine 再持久化，异常可穿透。现先 prepare 客户端，再持久化，最后 assignment-only commit；预期异常转为 chat 页 flash。                     | `test_model_switch_persistence_failure_keeps_engine_and_storage` 及既有成功切换测试；缺 Key/fake 存储失败后继续使用旧模型。 |
| C   | 连接探测把空正文当失败，且只接受 `astream`。现复用 `client_factory`，接受有效空文本流及 `ainvoke`，无效结构返回失败。                                                    | ModelManager/TUI 连接测试；fake client 成功、空正文与异常路径均不访问网络。                                                 |
| D   | 内置 YAML 是一句话，初始化按名称跳过旧记录。现五个完整角色 prompt，并按内置身份原地同步 description/system_prompt，保留 ID，不覆盖自定义同名预设。                       | `test_initialize_updates_builtin_in_place_without_touching_custom`、ChatEngine system message 测试；重复初始化保持幂等。    |
| E   | 流式标签只显示 `[ AI ]`。现按当前轮开始时的 model/preset 快照输出统一标签；旧历史无元数据时维持兼容标签。                                                                | TUI 流渲染与预设格式化测试；切换后下一轮标签使用新配置。                                                                    |
| F   | 导出和预设管理混用直接反馈与 flash。现相关重绘路径写入 `_pending_flash`，下一轮 `_begin_page` 消费一次后绘制完整页。                                                     | 既有 flash 顺序/单次消费测试及模型连接错误测试；预设只读、导出成功/错误均与下一页同屏。                                     |
| G   | parser 只把英文逗号换为空格。现仅在序号解析器内规范化 `，；－`，支持中英文逗号/分号、范围、去重，拒绝空段、倒序、非数字和越界。                                          | Unicode 参数化 parser 测试；输入 `1，3，4` 返回三个稳定索引。                                                               |
| H   | 搜索/导出标题缺用户；导出列表由 widget 在条目拼装后形成标题。现入口与结果页传当前 User，导出先输出主标题/次分隔线再逐项输出。                                            | 页面渲染测试与 25+ 项顺序人工检查：标题先于 `[1]`，提示位于列表之后。                                                       |

## 脱敏 fake/mock 演练

使用临时 SQLite、fake client、假密钥和 Rich record
console 执行相关 TUI/manager 测试。覆盖 thinking 生命周期、模型切换成功/失败恢复、连接成功/失败、完整 system
message 注入、AI 标签、中文逗号解析、一次性反馈和用户标题。未读取真实
`.env`，未发起真实供应商请求。

已知限制：旧 AI 消息 schema 没有逐消息模型/预设元数据，因此历史消息不伪造标签快照；真实供应商连接仍需用户以有效配置自行确认。

## 用户复测补充

用户提供的 traceback 来自旧的直接 `select_model`
路径，同时暴露出第三方 factory 抛出非预期异常时仍可能穿透的风险。`switch_chat_model`
已增加最终受控异常边界：仅记录异常类型和目标模型，不记录可能包含密钥的异常正文；界面显示脱敏错误并恢复旧聊天页。`test_help_model_switch_factory_runtime_error_is_controlled`
通过 `/help -> /model`
的真实嵌套命令路径验证 RuntimeError 不退出程序，engine/session/storage 均保持
`mock-chat`。

连接测试误报的实际根因是 `_probe_model_connection` 调用
`model.astream([])`，与正常聊天的 LangChain 消息契约不同；部分 OpenAI 兼容服务拒绝空
`messages`。现改为发送一条要求仅回复 `OK` 的最小 `HumanMessage`，同步用于 `astream` 和
`ainvoke`，同时保留“有效空正文响应也成功”的判断。`test_connection_probe_uses_valid_minimal_human_message`
使用明确拒绝空列表的 fake client 验证该修复。

第二次用户复测显示重启后的进程没有 `API_KEY` 环境变量，而 `ConfigManager` 已从 `.env`
将密钥安全加载进 `ChatEngineConfig`。`ModelClientFactory` 过去只查
`os.environ`，造成同一进程新增模型后可聊天、重启后测试连接和新建聊天均报缺 Key。factory 现对统一的
`API_KEY` 使用 `config.api_key`
作为安全回退，不打印密钥；新建会话在写入数据库前 prepare 客户端，恢复会话也在进入循环前受控验证，失败只设置 flash 并返回，不再产生 traceback。对应回归为
`test_model_factory_uses_api_key_loaded_into_config` 和
`test_entering_chat_with_unavailable_model_is_controlled`。

反馈遮盖复测确认聊天未知命令、历史会话和用户管理仍有“直接打印后循环立即清屏”的旧路径。现聊天命令通过
`_redraw_chat_feedback` 统一执行 flash -> begin_screen -> Chat
header；历史/用户/批量导出均改为 pending flash 后由下一轮 `_begin_page`
单次消费。聊天导出和模型请求失败也重绘完整聊天页；从历史/搜索进入聊天时同步
`_current_preset`，避免重绘标签丢失。`test_unknown_chat_command_flash_precedes_complete_redrawn_chat_page`
精确输入 `/menu'`，断言错误先于新 Chat 标题、仅出现一次且下一次输入提示继续被调用。

启动用户状态检查已由静态 `...` 改为 Rich Live 原位动画，约每 400ms 按
`. -> .. -> ... -> .`
循环。真实用户查询和最短展示时间异步进行；成功、异常和取消均 cancel/await 动画任务后再进入下一页，record
console 不追加多行。`test_startup_status_cycles_one_two_three_dots` 覆盖循环文本。

聊天等待块现从等待开始即显示该轮快照标签：`[ AI ] (model | preset)`，下一行执行 thinking 点数动画。首个非空文本到达后 transient
Live 被清除，再输出一次正式标签和正文，因此等待期间可见上下文、持久输出不重复。`test_chat_waiting_block_includes_model_and_preset_label`
覆盖模型与内置预设标签。
