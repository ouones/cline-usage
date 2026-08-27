---
name: cline-usage
description: Query current ClinePass usage percentages and reset times when the user asks about Cline or ClinePass quotas, usage, remaining limits, or resets. Requires a CLINE_API_KEY environment variable; do not use this skill for unrelated Cline configuration questions.
---

# Cline 用量查询

用于查询当前 ClinePass 的 5 小时、周和月用量，以及各窗口的重置时间。

## 查询方式

1. 优先使用环境变量 `CLINE_API_KEY`。不要把 Key 写入文件、命令行参数、Skill 内容、聊天记录或日志。
2. 运行本 Skill 附带的 `scripts/query_cline_usage.py`。它只执行一次只读 `GET` 请求。
3. 读取脚本返回的 JSON，并向用户展示每个限额窗口的已使用百分比和重置时间。将 `resetsAt` 转换为用户所在时区；无法确定时区时同时保留 UTC。
4. 按 `type` 映射窗口：`five_hour` → 5 小时，`weekly` → 周，`monthly` → 月。未知类型不要丢弃，原样标记后展示。

## 接口和可靠性

脚本请求：

```text
GET https://api.cline.bot/api/v1/users/me/plan/usage-limits
Authorization: Bearer <CLINE_API_KEY>
```

这是 Dashboard 使用的限额接口；它可能不是长期稳定承诺的公开 API。接口不可用时，明确报告 HTTP 状态或网络错误，不要根据历史结果猜测当前用量，也不要自动改用会话 Cookie。

## 凭据和错误处理

- 缺少 `CLINE_API_KEY`：说明需要先配置环境变量，不要要求用户把 Key 写进文件。
- `401` 或 `403`：提示 Key 无效、过期或无权访问。
- `404`：提示接口路径可能已变更，并说明当前无法查询。
- `429`：提示请求频率受限；不要循环重试。
- `5xx` 或网络错误：报告服务暂时不可用。
- 响应不是合法 JSON、缺少 `data.limits` 或字段类型异常：报告响应格式无法识别，不要伪造结果。

任何输出都不得包含完整 API Key、`Authorization` 请求头或其他认证材料。若用户直接在聊天中粘贴了 Key，只为当前一次请求使用，并提醒其立即撤销或轮换。
