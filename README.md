# yoyo-agent

A minimal, extensible Python agent harness.

## 状态

v0.1：最小 ReAct Agent Loop 已实现——DeepSeek（OpenAI 兼容接口）+ `Read` / `Bash` 工具 + CLI。

## 快速开始

```bash
uv sync
cp .env.example .env   # 填入 LLM_API_KEY（其余保持默认即可）
uv run yoyo-agent --version
uv run yoyo-agent "读一下 README.md 第一行写了什么"
uv run pytest
```

## 目录

```
src/yoyo_agent/
├─ cli.py          入口：组装 model / toolkit / agent 并运行
├─ message/        Msg + 内容块（TextBlock / ToolCallBlock / ToolResultBlock）
├─ credential/     各供应商凭据（DeepSeekCredential）
├─ model/          ChatModelBase + ChatResponse / ChatUsage + DeepSeekChatModel
├─ formatter/      Msg -> 各家 API 消息格式（DeepSeekChatFormatter）
├─ tool/           ToolBase / ToolResponse / Toolkit + 内置 Read / Bash
├─ agent/          Agent：ReAct 循环
└─ _utils/         内部小工具
tests/             pytest
docs/              架构与路线
```
