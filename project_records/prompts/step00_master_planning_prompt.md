# Step 00 Master Planning Prompt 原文

```text
# Files mentioned by the user:

## 需求说明文档.md: C:/Users/liuzihao/Desktop/需求说明文档.md

## My request for Codex:
你现在是本项目的 CTO + 架构师 + 高级 Python 工程师。

我要你基于当前工作区的《需求说明文档.md》，完成一个教学型 LangChain 多轮会话项目。

项目名称：langchain-chat

核心要求：

1. 必须完整满足《需求说明文档.md》中的所有要求。
2. 技术栈必须严格使用 Python 3.10+、uv、asyncio、langchain、langchain-core、
   langchain-openai、aiosqlite、aiomysql、rich、prompt_toolkit、pydantic、
   pydantic-settings、python-dotenv、pyyaml、pytest、pytest-asyncio、ruff。
3. 架构必须是分层架构：业务层 / 数据模型层 / 存储层 / 接口定义层 / UI 实现层。
4. 全链路异步：LLM 调用、文件 IO、数据库读写、用户输入全部 async/await。
5. 当前只实现 TUI，WebUI 只做接口预留。
6. H1-H5 后期功能必须预留接口和数据结构。
7. H2 多模型并行对比必须完成接口、数据结构、mock/stub 服务和测试；默认不调用真实多模型 API。
8. 不允许硬编码 API Key、数据库密码、真实 token。
9. .env 必须 gitignore，.env.example 必须提交。
10. data/、logs/、sqlite 数据库文件必须 gitignore。
11. 必须有 mock 模式，保证没有真实 API Key 也能运行测试。
12. 每一步必须 git commit + git tag，支持任意回退。
13. 每一步必须写中文 3W1H 教学说明。
14. 代码必须有必要的中文注释，但不要写无意义注释。
15. 必须额外创建 project_records/ 文件夹，保存全量 Prompt 历史、Session logs、Git Commit History。
16. 每步完成后不要自动进入下一步，必须等待人工确认。

本阶段只做需求分析和架构设计，不写业务代码。

你必须完成以下事项：

A. 读取并总结《需求说明文档.md》

- 输出功能编号 A1-H5 的需求拆解。
- 标出必须实现、接口预留、测试覆盖、文档覆盖四类要求。
- 如发现文档内部冲突，必须明确说明你的处理策略。
- 特别注意：
  - A1 多轮对话必须体现 LangChain Memory 机制，不得只用普通 list 拼接历史后宣称完成。
  - A3 用户输入也属于全链路异步。
  - C6 要求异常退出不丢失用户消息。
  - H2 基础功能完成后必须实现接口、数据结构、mock/stub 对比服务和测试。

B. 创建项目记录目录

- project_records/prompts/
- project_records/session_logs/
- project_records/git_history/
- project_records/review_reports/
- project_records/command_outputs/

C. 保存本 Prompt 原文

- 保存到 project_records/prompts/step00_master_planning_prompt.md
- 必须完整保存，不要摘要。

D. 生成架构设计文档

创建 docs/architecture.md，必须包含：

- 需求边界
- 技术栈
- 分层架构图
- 模块职责
- 数据流
- 异步调用链
- LangChain Memory 设计策略
- 存储层设计
- TUI 与未来 WebUI 解耦方式
- H1-H5 预留策略
- 安全策略
- 测试策略
- Git 与记录策略
- 3W1H 教学说明

E. 生成需求追踪矩阵

创建 docs/requirements_traceability_matrix.md，表格字段：

- Requirement ID
- Requirement Description
- Implementation File(s)
- Test File(s)
- Status: Planned / Implemented / Tested / Verified / Interface Reserved / Stub Tested
- Notes

现在所有状态先写 Planned。

H1/H3/H4/H5 后续应标记为 Interface Reserved。H2 后续应至少标记为 Stub Tested。

F. 生成分阶段实施计划

创建 docs/implementation_plan.md，必须把项目拆成以下阶段：

- Step 1：项目骨架、uv 环境、配置文件、gitignore
- Step 2：Pydantic 数据模型与存储接口
- Step 3：SQLite/File/MySQL 存储后端与 init_db
- Step 4：用户管理、预设管理、会话管理
- Step 5：ChatEngine、LangChain Memory、astream、mock、token、超时重试、模型切换
- Step 6：TUI 菜单与聊天界面，prompt_toolkit 异步输入
- Step 7：搜索、导出、统计、结构化日志、配置管理
- Step 8：H1-H5 预留接口，多模型对比 stub
- Step 9：集成测试、代码审查、安全审查、文档完善
- Step 10：Gitee 提交准备

G. 写 Session log

保存到 project_records/session_logs/step00_session_log.md，必须包含：

- 本阶段目标
- 阅读到的关键需求
- 架构决策
- 未实现内容
- 下一阶段计划
- 3W1H 说明

H. Git 操作

执行：

- git init，如果已经初始化则跳过
- git status
- git add .
- git commit -m "docs: analyze requirements and define architecture plan"
- git tag step00-planning

I. 写 Git Commit History

保存到 project_records/git_history/step00_git_history.md，包含：

- git status 摘要
- commit message
- commit hash
- tag
- git log --oneline --decorate --graph --all 输出

限制：

- 不要写业务代码。
- 不要安装无关依赖。
- 不要编造命令结果。
- 如果某个命令失败，必须记录失败原因并修复；同一问题最多尝试两次，仍失败则停止并输出人工介入建议。
- 完成前必须逐条自检本 Prompt 中所有 bullet，不允许只做摘要式完成。

完成后输出：

1. 本阶段完成摘要；
2. 新增/修改文件列表；
3. 测试或检查结果；
4. commit hash；
5. tag 名称；
6. 已知风险；
7. “请人工确认后再发送 Step 1 Prompt”。
```
