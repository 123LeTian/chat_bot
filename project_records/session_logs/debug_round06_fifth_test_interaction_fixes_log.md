# Debug Round 06 session log

| 问题 | 根因 | 实现 | 测试与结果 |
|---|---|---|---|
| 1 默认选择 | 旧提示/标识且预设无稳定 ID 持久化 | `app.py`, `screens.py`, `preset_manager.py` | 默认标识、Enter、重载及删除回退通过 |
| 2 反馈颜色 | flash 输出普通字符串 | `screens.render_flash` | Rich/TUI 回归通过 |
| 3 聊天空输入 | strip 为空直接 continue | `_run_chat_loop` error flash + 整页重绘 | `test_real_chat_loop_rejects_two_blank_turns_then_sends_once` 通过；仅一组消息 |
| 4 敏感输入 | 非敏感字段验证晚于 Key prompt | `_flow_model_config` 前置验证 | 非法 URL/变量名不询问 Key |
| 5 dotenv | 无模板创建/补缺 | `_ensure_dotenv_structure` 原子写 | 临时模板创建、自定义 Key、元数据无 secret 通过 |
| 6 连接失败 | probe 异常越过边界 | `test_connection` 受控 False | timeout 异常无崩溃/traceback |

脚本路径使用 fake prompt/client 和临时数据，无网络调用，无敏感值记录。
