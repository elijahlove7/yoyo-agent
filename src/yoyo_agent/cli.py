"""yoyo-agent CLI 入口：一条命令，进入 ReAct 循环。"""

from __future__ import annotations

import argparse
import asyncio
import os
import sys

from dotenv import load_dotenv

from . import __version__
from .agent import Agent
from .credential import DeepSeekCredential
from .message import UserMsg
from .model import DeepSeekChatModel
from .session import JsonlSessionStore
from .tool import Bash, Read, Toolkit

SYSTEM_PROMPT = (
    "You are yoyo, a helpful coding agent running in a shell workspace. "
    "Use the provided tools when they help; inspect files before answering. "
    "Reply in the same language as the user."
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="yoyo-agent",
        description="A minimal, extensible Python agent harness.",
    )
    parser.add_argument("-V", "--version", action="version", version=f"yoyo-agent {__version__}")
    parser.add_argument(
        "--session",
        metavar="ID",
        help="在指定会话里续跑：历史读写 .yoyo/sessions/<ID>.jsonl，下次用同一个 ID 接着聊",
    )
    parser.add_argument("task", nargs="*", help="要交给 agent 的任务")
    args = parser.parse_args(argv)

    if not args.task:
        parser.print_help()
        return 0

    load_dotenv()
    api_key = os.environ.get("LLM_API_KEY")
    if not api_key:
        print("缺少 LLM_API_KEY：请把 .env.example 复制为 .env 并填入你的 key", file=sys.stderr)
        return 1

    model = DeepSeekChatModel(
        credential=DeepSeekCredential(
            api_key=api_key,
            base_url=os.environ.get("LLM_BASE_URL", "https://api.deepseek.com"),
        ),
        model=os.environ.get("LLM_MODEL", "deepseek-chat"),
    )
    toolkit = Toolkit(tools=[Read(), Bash()])
    store = JsonlSessionStore() if args.session else None
    agent = Agent(
        name="yoyo",
        system_prompt=SYSTEM_PROMPT,
        model=model,
        toolkit=toolkit,
        session_id=args.session,
        store=store,
    )
    if store is not None and args.session:
        history = store.load(args.session)
        if history:
            agent.load_state_dict({"memory": history})

    task = " ".join(args.task)
    reply = asyncio.run(agent.reply(UserMsg("user", task)))
    print(reply.text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
