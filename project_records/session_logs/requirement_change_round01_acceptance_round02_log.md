# REQ-001 第二次验收 Session Log

## 3W1H

| 维度 | 记录                                                                                                                     |
| ---- | ------------------------------------------------------------------------------------------------------------------------ |
| What | 对《需求说明文档》全文与 REQ-001 做第二次完整验收，并处理第二次人工 TUI 检验反馈。                                       |
| Why  | 原验收脚本仍使用 round01 标识，只做单轮对话且只查询 users 残留，不能证明本轮要求的完整业务链和五表清理。                 |
| Who  | Codex 执行静态审计、自动化与隔离 MySQL 验收；用户负责最终 TUI 人工操作确认。                                             |
| How  | 先恢复 Git/文档上下文，再跑门禁；最小修改验收脚本和回归测试；执行 dev/test/prod 真流；生成脱敏记录，不提交用户基线改动。 |

## 关键决策

- 不读取或输出任何真实 `.env*` 内容，只用 ConfigManager 加载已选环境。
- 保留用户 `uv.lock` 镜像重写和旧外部集成报告，不格式化、不提交。
- H1/H3/H4/H5 按接口预留判断；H2 按可并发、失败隔离的 mock/stub 判断。
- 精确 frozen 命令受镜像 TLS 阻塞后，不改写锁文件；使用本地无同步等价路径继续验证。
- 人工 TUI 反馈按实际覆盖范围记录；未展示和修复后未重测的项目不伪记为通过。

## 实际命令摘要

- Git 基线：status、branch、HEAD、log、tag、ignore、tracked env。
- 质量门禁：smoke、lock check、Python 3.12/3.10、各专项 pytest、ruff、全量 pytest、diff
  check。
- 外部运行：Docker
  inspect（仅镜像/运行态）；`python -m scripts.verify_multi_environment`。
- 清理：首轮脚本失败残留的 1 个 dev 用户按查询到的精确 ID 删除；随后脚本增加未完成环境 finally 清理。

## 修改

- `scripts/verify_multi_environment.py`：round02 标识、预设、两轮流式/Memory、token、模型切换、搜索、重命名、导出、五实体 MySQL 查询、事务、失败清理。
- `tests/test_integration_flow.py`：本轮前缀和五表 marker 回归。
- README、architecture、traceability matrix、需求变更登记：补充真实证据和运行边界。
- 本轮 prompt、report、session log、quality output、Git history 记录。

## 两次修正

1. 首次真流发现 token 更新调用未使用关键字参数；改为显式 prompt/completion 参数。
2. 第二次真流发现 Memory 数量断言错误；按“用户消息已预存、不重复追加”契约改为system + 三条历史，并直接断言两轮用户内容存在。

## 第二次人工检验反馈

- 模型管理：自定义模型目录、连接测试和模型发现流程可用；连接成功与菜单错误严格区分。
- 对话正确性：三层 Prompt 分离平台规则、角色预设和会话上下文；模型名称与角色不再混淆。
- 对话语气：身份回答按中英文和内置角色自然表达，保留每轮 token 统计。
- 导航：`/help -> /menu` 从历史加载的聊天中直接返回主菜单，不再回落历史页。
- 历史操作：纯数字不再隐式加载，必须按界面契约输入 `l` 后再输入序号。
- 自动化：相关回归加入 ChatEngine/TUI 套件；最终全量 `196 passed, 1 skipped`。

## 未完成项

- TUI M2/M7/M9 及本轮修复后的重启复测仍缺人工证据。
- 精确 `uv run --frozen --python 3.10 ...` 镜像下载：阻塞；等价 Python
  3.10 核心矩阵已通过。
- 本轮创建修复与 Git history 记录提交；不创建完成验收 annotated tag。
