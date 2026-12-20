# yoyo-agent 架构（目标）

起点：单文件最小 loop。目标：8 个可替换边界。

## 模块边界

| 模块 | 职责 |
|---|---|
| `loop.py` | Agent Loop：调模型 → 执行工具 → 回灌结果；步数/终止/重试 |
| `model.py` | 模型适配：流式、tool-call 解析、token 计费（OpenAI 兼容） |
| `tools/` | 工具注册、JSON Schema 校验、错误回灌、并行、MCP |
| `context.py` | 上下文预算、压缩、大输出 offload |
| `session.py` | 会话事件日志（JSONL）、resume / fork |
| `policy.py` | 权限模式、审批 hook、沙箱 |
| `trace.py` | trace / span、成本统计、回放 |
| `cli.py` | CLI / HTTP 入口 |

## 演进路线

| 版本 | 内容 | 验收 |
|---|---|---|
| v0.1 | 最小 loop + 2 工具（read_file / bash）+ JSONL 轨迹 | `uv run yoyo-agent "..."` 跑通任务 |
| v0.2 | 工具注册 / schema 校验 / 错误回灌 / 重试 | 参数错不崩，错误能回给模型 |
| v0.3 | 会话持久化 + resume | 可恢复同一会话 |
| v0.4 | 上下文预算 + 摘要压缩 | 长对话不超限 |
| v0.5 | 权限 + 审批 hook + 沙箱 | 危险命令需审批 |
| v0.6 | MCP + Skills + 子 agent | 能接入外部工具与技能 |
| v0.7 | 评测集 + trace 回放 | 10 个任务可回归评测 |
| v1.0 | SDK / API 化，或换 LangGraph 运行时 | 对外稳定 |

## 设计原则

- loop 只调用接口（Protocol / ABC），不直接依赖具体实现
- 新能力通过 hook（before_model / after_tool 等）挂载，不改 loop
- 每一块都可替换：模型、工具、存储、沙箱、UI
- 每步都有事件日志，便于调试、回放和评测
