# Debug Round 05 session log

日期：2026-07-11（Asia/Shanghai）

## 开始状态

- 项目根目录：`C:/Users/liuzihao/Desktop/project1`
- 分支：`master`
- 开始 HEAD：`7f28911 fix: remove duplicate tui prompts and restore user feedback`
- 用户既有未提交修改：`uv.lock`，本轮未修改、未暂存。

## A-D 检查表

| 项目 | 实现 | 失败于旧实现的新测试 |
|---|---|---|
| A 一次性反馈 | `FlashMessage` pending 状态由 `_begin_page` 在清屏后、页面主分隔线前消费 | 新会话反馈顺序/仅一次、已有会话无创建反馈 |
| B 无效输入恢复 | 主菜单、模型选择、预设选择、模型管理将错误保存至下一次完整重绘 | 主菜单无效后错误位于完整菜单前且不残留 |
| C 固定 mock | 固定本地回复；内置 mock 的 event/message/session/TUI token 为 0/0 | 不同输入/多轮同文案、跨持久化累计为零 |
| D 自定义模型 | 必填校验、安全 dotenv 更新、隐藏输入、统一 factory、切换/恢复/测试连接真实构造 | 非法配置无副作用、密钥不进 JSON、缺环境变量不回退 mock |

## 安全复核

- 自动化测试只使用 `tmp_path` 与 fake 客户端，未访问真实模型网络。
- 未读取或记录项目 `.env` 内容；仅验证 `.env` 由 `.gitignore` 排除。
- 未使用依赖同步；用户的 `uv.lock` 保持未暂存。
- 全文运行时复核未命中旧 `Mock(`、`历史消息数` 或新增模型“可空”提示。
