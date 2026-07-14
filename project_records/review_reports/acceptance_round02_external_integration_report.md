# 第二轮真实外部集成验证报告

> 历史说明：本报告记录 2026-07-12 当时的受控验证状态。后续真实 MySQL、三环境隔离、Token
> usage 路径和完整回归结论，以
> `acceptance_round02_mysql_integration_recheck_report.md`、
> `acceptance_round03_manual_review_report.md` 及
> `requirement_change_round01_acceptance_round02_report.md` 为准。

日期：2026-07-12

## 验证范围

- 真实 LLM 集成：已执行 1 次受控短提示流式调用。
- 真实 MySQL 集成：因配置与隔离性检查未通过，未建立连接、未建表、未写入。
- 人工 TUI：用户已完成，本轮未重复。

## 基线

- 分支：`master`
- HEAD：`caa94b410e9d2dc2115114774f96029798de723e`
- 第二轮验收 tag：`acceptance-round02-v1`（存在）
- 开始前已有用户改动：`src/core/model_manager.py`、`tests/test_model_manager.py`、
  `uv.lock`，以及未跟踪的
  `project_records/prompts/step15_multi_environment_config_prompt.md`。
- 本轮未还原、覆盖、格式化或暂存上述改动。

## 真实 LLM 结果

结论：**通过（认证、网络、真实模型请求、流式分块和完成事件）**。

| 检查项                                    | 结果                    |
| ----------------------------------------- | ----------------------- |
| `API_BASE_URL` / `API_KEY` / `MODEL_NAME` | `[已配置]`              |
| 外部调用次数                              | 1                       |
| 重试次数                                  | 0                       |
| 短提示                                    | 要求仅回复 `OK`         |
| 流式分块                                  | 35 个，非空             |
| 完成事件                                  | 已收到                  |
| 返回模型标识                              | 与配置一致              |
| 短回复                                    | 与预期一致              |
| 产品层 Token 统计                         | prompt 6 / completion 1 |

限制：当前 `ChatEngine.stream_chat()` 在完成时将 `None`
传给 Token 解析逻辑，因此上述 Token 数是产品的本地估算值，不是供应商 usage 元数据。真实供应商 Token 元数据仍未验证。未主动制造限流或网络故障，真实限流与重试行为也未验证。

## 真实 MySQL 结果

结论：**阻塞**。

| 检查项                                         | 结果             |
| ---------------------------------------------- | ---------------- |
| `MYSQL_PORT` / `MYSQL_DATABASE`                | `[已配置]`       |
| `MYSQL_HOST` / `MYSQL_USER` / `MYSQL_PASSWORD` | `[未配置]`       |
| 隔离测试数据库可确认                           | 否               |
| 实际连接 / 建表 / CRUD / 事务                  | 未执行           |
| 验收测试数据                                   | 未创建，无需清理 |

数据库名未呈现明确的 `test`、`qa`、`sandbox`、`acceptance`、`isolated`、 `dev`
等隔离测试标识，同时连接所需配置不完整。依据安全边界，本轮在连接前停止，没有对任何 MySQL 实例执行读取或写入。

## 综合结论

第二轮遗留项中，真实 LLM 的最小主链路验证通过；真实供应商 Token 元数据、限流和故障重试仍未验证。真实 MySQL 集成因配置不完整且无法确认隔离测试环境而阻塞。因此外部集成验收仍为**有条件通过**，不能表述为真实 LLM/MySQL 生产部署完全通过。

本报告不包含 API Key、数据库密码、Authorization header、连接字符串或其他敏感原文。
