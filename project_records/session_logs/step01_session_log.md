# Step 01 Session Log

## 本阶段目标

Step
1 的目标是创建项目骨架、uv 项目配置、基础配置文件、README、smoke 检查入口和项目骨架测试。当前阶段不实现业务逻辑，不进入 Step
2。

## 完成内容

- 在当前仓库根目录创建项目目录结构，没有新建嵌套的 `langchain-chat/` 项目目录。
- 创建 `config/`、`src/`、`tests/`、`scripts/` 等目录。
- 本地创建 `data/sqlite/`，但 `data/` 按要求被 `.gitignore` 忽略，不提交运行期数据。
- 创建 `pyproject.toml`，使用 uv 管理项目，并声明 Python 3.10+ 与指定依赖。
- 创建 `requirements.txt` 作为 pip 兼容依赖清单。
- 创建 `.env.example`，只包含占位变量，不包含真实密钥。
- 创建 `.gitignore`，忽略 `.env`、`data/`、`logs/`、数据库文件、虚拟环境和缓存目录。
- 创建 `config.yaml`、`config/presets.yaml`、`config/logging.yaml`，并加入中文说明。
- 创建 `src/main.py`，支持 `uv run python -m src.main --smoke`，只做无阻塞骨架检查。
- 创建各模块 `__init__.py` 占位文件。
- 创建 `README.md` 初版，说明 uv 安装、配置、运行和测试方式。
- 创建 `tests/test_project_scaffold.py`，覆盖核心目录、配置文件、`.gitignore`、main
  import 和 smoke 不阻塞。
- 更新 `docs/requirements_traceability_matrix.md`，将 Step 1 覆盖的配置骨架状态更新为
  `Implemented`，其他业务能力保持 `Planned`。
- 保存本阶段 Prompt 原文到 `project_records/prompts/step01_project_scaffold_prompt.md`。
- 保存质量命令输出摘要到 `project_records/command_outputs/step01_quality_output.md`。

## 命令输出摘要

| 命令                                | 结果                                 | 说明                                                                                         |
| ----------------------------------- | ------------------------------------ | -------------------------------------------------------------------------------------------- |
| `uv --version`                      | 通过                                 | uv 版本为 0.11.27。                                                                          |
| `uv sync`                           | 首次失败，重试成功                   | 默认镜像 `pypi.tuna.tsinghua.edu.cn` TLS 握手失败；使用官方 PyPI 索引后成功。                |
| `uv run python -m src.main --smoke` | 首次失败，重试成功                   | 首次因 uv 自动同步访问默认镜像失败；指定 `UV_DEFAULT_INDEX=https://pypi.org/simple` 后成功。 |
| `uv run ruff check .`               | 首次发现 import 排序问题，修复后通过 | 使用 `ruff check . --fix` 修复 2 个 import 排序问题。                                        |
| `uv run pytest -q`                  | 通过                                 | 5 个测试全部通过。                                                                           |

## 失败与修复

1. `uv sync` 首次失败：
   - 原因：默认镜像 `https://pypi.tuna.tsinghua.edu.cn/simple/` TLS 握手失败。
   - 修复：执行 `uv sync --default-index https://pypi.org/simple`。
   - 结果：成功。

2. `uv run` 首次执行 smoke、ruff、pytest 时失败：
   - 原因：`uv run` 自动同步仍访问默认镜像。
   - 修复：命令前设置 `$env:UV_DEFAULT_INDEX='https://pypi.org/simple'`。
   - 结果：smoke、ruff、pytest 后续均可运行。

3. ruff 发现 import 排序问题：
   - 原因：新增 Python 文件 import block 未按 ruff/isort 规则排序。
   - 修复：执行 `uv run ruff check . --fix`。
   - 结果：最终 `All checks passed!`。

## 未实现内容

- 未实现业务层、数据模型层、存储后端、接口协议、TUI、LangChain Memory 或 ChatEngine。
- 未连接真实 LLM API。
- 未创建真实 `.env`。
- 未创建真实业务数据。
- 未进入 Step 2。

## 下一阶段计划

等待人工确认后，Step 2 将实现 Pydantic 数据模型与存储接口。

## 3W1H 说明

| 框架 | 说明                                                                                             |
| ---- | ------------------------------------------------------------------------------------------------ |
| What | 本阶段建立项目骨架、配置文件、uv 依赖声明、smoke 入口和基础测试。                                |
| Why  | 稳定骨架能让后续每一层实现都有固定位置、固定验证方式和清晰回退点。                               |
| Who  | 面向后续实现者、学习者和审查者，帮助大家理解项目从空仓库到可验证骨架的第一步。                   |
| How  | 通过配置文件、占位包、README、smoke 检查、pytest 和 ruff，把“能启动、能检查、能回退”先建立起来。 |
