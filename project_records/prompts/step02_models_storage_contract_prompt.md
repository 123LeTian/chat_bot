# Step 02 Models Storage Contract Prompt 原文

```text
当前 Step 1 已完成人工确认，现在继续执行 Step 2。

当前 Git 状态：
- 当前分支：master
- 工作区干净
- Step 0 已完成并有 tag：step00-planning、step00-git-history-record
- Step 1 已完成并有 tag：step01-scaffold
- Step 1 主提交：629892aa2797a2f7e7f741331409462ab2234194
- Step 1 Git history 记录补充提交：7438bd797860e066cd977ab6220a180206d0c539

重要执行要求：
1. 请不要重新 git init。
2. 请不要进入 Step 3。
3. 请不要重做 Step 0 或 Step 1。
4. 请不要新建嵌套的 langchain-chat/ 文件夹。
5. 当前仓库根目录就是 langchain-chat 项目根目录。
6. Step 2 只实现 Pydantic 数据模型与存储接口，不要实现 SQLite/MySQL/File 具体后端。
7. 继续严格遵守记录流程：保存 Prompt 原文、写 Session log、写 command output、更新需求矩阵、执行 smoke/ruff/pytest、git commit、git tag、写 Git history。
8. 完成后必须输出完成摘要、文件列表、测试结果、commit hash、tag、已知风险，并提示“请人工确认后再发送 Step 3 Prompt”。

下面开始执行 Step 2：现在开始 Step 2：Pydantic 数据模型与存储接口。

请严格执行总控流程：先保存本 Prompt，再实现，再测试，再更新日志和 Git。

本阶段目标：
1. 实现 src/models/schemas.py。
2. 实现 src/storage/base.py。
3. 实现 src/storage/factory.py 的接口骨架。
4. 定义 H1-H5 所需的预留数据结构基础类型。
5. 补充测试。
6. 更新需求追踪矩阵。

必须实现的数据模型：
- User
- Session
- Message
- Preset
- UserConfig

字段必须符合需求说明文档：
User:
- id
- username，唯一性由存储层保证
- default_model
- default_preset_id，可为空
- created_at
- updated_at

Session:
- id
- user_id
- title
- model_name
- preset_id，可为空
- total_prompt_tokens
- total_completion_tokens
- created_at
- updated_at

Message:
- id
- session_id
- role，取值 human / ai / system
- content
- prompt_tokens
- completion_tokens
- created_at

Preset:
- id
- user_id，可为空，None 表示系统内置
- name
- description
- system_prompt
- is_builtin
- created_at
- updated_at

UserConfig:
- id
- user_id
- key
- value
- updated_at

额外预留模型：
- ModelCompareRequest
- ModelCompareResult
- MultimodalInput
- AudioInput
- ToolCallRequest
- ToolCallResult

要求：
1. 使用 Pydantic。
2. 时间字段使用 datetime。
3. id 可以使用 str，默认生成 uuid4。
4. 对 username、content、name 等字段做基本校验。
5. Message.role 必须用 Literal 或 Enum 限制。
6. 模型必须可序列化。
7. 代码必须有必要中文注释。
8. 不能把预留功能写成完整实现，必须清楚标记为 interface/stub 数据结构。

StorageBackend 抽象接口必须包含：
用户：
- create_user
- get_user_by_username
- get_user_by_id
- list_users
- delete_user

预设：
- create_preset
- get_preset
- list_presets
- update_preset
- delete_preset

会话：
- create_session
- get_session
- list_sessions
- rename_session
- delete_session

消息：
- add_message
- list_messages
- search_messages

统计/导出：
- update_session_tokens
- get_session_token_stats

配置：
- get_user_config
- set_user_config

生命周期：
- initialize
- close

StorageFactory：
- 根据 config 的 storage.type 返回对应后端。
- 本阶段只允许返回 NotImplemented 或占位导入，不要实现具体后端。

测试要求：
创建 tests/test_schemas.py 和 tests/test_storage_contract.py。
测试至少覆盖：
- User 可创建
- Message role 校验
- Preset builtin/user private 区分
- Session token 默认值
- 模型可序列化
- 预留模型可创建
- StorageBackend 是抽象类，不能直接实例化
- StorageBackend 子类缺方法会报错

更新需求矩阵：
- 数据实体相关条目更新为 Implemented/Tested。
- 存储后端具体实现仍为 Planned。
- H1-H5 相关条目暂时保持 Planned 或 Interface Planned。

记录要求：
1. 保存本 Prompt 到 project_records/prompts/step02_models_storage_contract_prompt.md。
2. 写 project_records/session_logs/step02_session_log.md。
3. 写 project_records/command_outputs/step02_quality_output.md。
4. 执行：
   - uv run python -m src.main --smoke
   - uv run ruff check .
   - uv run pytest -q
5. git add .
6. git commit -m "feat: define pydantic schemas and storage contract"
7. git tag step02-models-storage-contract
8. 写 project_records/git_history/step02_git_history.md。

限制：
- 不要实现 SQLite/MySQL/File 后端。
- 不要引入 ORM。
- 不要硬编码路径。
- 不要跳过测试。
- 完成前必须逐条自检本 Prompt 中所有 bullet。

完成后输出摘要、测试结果、commit hash、tag、已知风险，并提示：
“请人工确认后再发送 Step 3 Prompt”
```
