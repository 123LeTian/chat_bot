# langchain-chat

教学型 LangChain 多轮会话项目。当前阶段只完成项目骨架、配置文件、uv 项目管理和无阻塞 smoke 检查；业务逻辑将在后续步骤逐步实现。

## 环境要求

- Python 3.10+
- uv

## 安装依赖

```bash
uv sync
```

## 配置方式

1. 复制 `.env.example` 为本地 `.env`。
2. 在 `.env` 中填写真实 API 或数据库配置。
3. 默认 `MOCK_MODE=true`，测试和教学流程不需要真实 API Key。

请不要提交 `.env`、`data/`、`logs/` 或数据库文件。

## 运行 smoke 检查

```bash
uv run python -m src.main --smoke
```

该命令只检查关键目录和配置文件是否存在，不进入交互界面，不连接真实 API，也不创建业务数据。

## 运行质量检查

```bash
uv run ruff check .
uv run pytest -q
```

## 后续实现

- Step 2：Pydantic 数据模型与存储接口。
- Step 3：SQLite/File/MySQL 存储后端与 init_db。
- Step 4：用户管理、预设管理、会话管理。
- Step 5：ChatEngine、LangChain Memory、astream、mock、token、超时重试、模型切换。
