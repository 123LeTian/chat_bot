# 调试第 06 轮：会话日志

| 问题 | 根因 | 实现 | 测试与结果 |
|---|---|---|---|
| 1 默认选择 | 旧提示/标识且预设无稳定 ID 持久化 | `app.py`, `screens.py`, `preset_manager.py` | 默认标识、Enter、重载及删除回退通过 |
| 2 反馈颜色 | 闪现反馈输出普通字符串 | `screens.render_flash` | Rich 终端界面回归通过 |
| 3 聊天空输入 | 去除空白后为空时直接继续循环 | `_run_chat_loop` 错误反馈 + 整页重绘 | `test_real_chat_loop_rejects_two_blank_turns_then_sends_once` 通过；仅一组消息 |
| 4 敏感输入 | 非敏感字段验证晚于密钥输入提示 | `_flow_model_config` 前置验证 | 非法 URL/变量名不询问密钥 |
| 5 环境文件 | 无模板创建/补缺 | `_ensure_dotenv_structure` 原子写 | 临时模板创建、自定义变量名、模型元数据无密钥值，测试通过 |
| 6 连接失败 | 探测异常越过边界 | `test_connection` 受控返回失败 | 超时异常无崩溃、无调用栈 |

脚本路径使用模拟输入、模拟客户端和临时数据，无网络调用，无敏感值记录。
