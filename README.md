# yoyo-agent

A minimal, extensible Python agent harness.

## 状态

v0.1：最小 ReAct Agent Loop 已实现——DeepSeek（OpenAI 兼容接口）+ `Read` / `Bash` 工具 + CLI。

v0.2：会话状态可持久化——`Msg` 无损序列化，对话历史按 JSONL 追加落盘；中断后可从断点续跑未完成的回合。

## 快速开始

```bash
uv sync
cp .env.example .env   # 填入 LLM_API_KEY（其余保持默认即可）
uv run yoyo-agent --version
uv run yoyo-agent "读一下 README.md 第一行写了什么"
uv run pytest
```

会话续跑（历史存在 `.yoyo/sessions/<ID>.jsonl`，已 gitignore）：

```bash
uv run yoyo-agent --session demo "我叫什么名字？先记住：我叫小明"
uv run yoyo-agent --session demo "我叫什么名字？"
```

断点续跑（中途网络失败 / Ctrl+C / 被 kill，历史已经写到了断点）：

```bash
uv run yoyo-agent --session demo            # 不带任务 = 接着上次未完成的回合继续跑
uv run yoyo-agent --session demo "新任务"   # 带任务 = 正常开启新回合
```

## 目录

```
src/yoyo_agent/
├─ cli.py          入口：组装 model / toolkit / agent 并运行
├─ session.py      会话持久化：SessionStore 接口 + JSONL 文件实现
├─ message/        Msg + 内容块（TextBlock / ToolCallBlock / ToolResultBlock）+ dict 互转
├─ credential/     各供应商凭据（DeepSeekCredential）
├─ model/          ChatModelBase + ChatResponse / ChatUsage + DeepSeekChatModel
├─ formatter/      Msg -> 各家 API 消息格式（DeepSeekChatFormatter）
├─ tool/           ToolBase / ToolResponse / Toolkit + 内置 Read / Bash
├─ agent/          Agent：ReAct 循环 + state_dict / load_state_dict
└─ _utils/         内部小工具
tests/             pytest
docs/              架构与路线
```
