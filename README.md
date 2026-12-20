# yoyo-agent

A minimal, extensible Python agent harness.

## 状态

v0.1 脚手架：目录与入口已就位，agent loop 尚未实现。

## 快速开始

```bash
uv sync
cp .env.example .env   # 填入 LLM_API_KEY 等
uv run yoyo-agent --version
uv run pytest
```

## 目录

```
src/yoyo_agent/   包源码（__init__.py / __main__.py / cli.py，业务模块待实现）
tests/            测试
docs/             架构与路线（architecture.md）
```
