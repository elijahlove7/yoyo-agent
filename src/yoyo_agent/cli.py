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
from .message import Msg, UserMsg
from .model import DeepSeekChatModel
from .plugin import load_plugin
from .session import JsonlSessionStore
from .tool import Bash, Read, Toolkit

SYSTEM_PROMPT = (
    "You are yoyo, a helpful coding agent running in a shell workspace. "
    "Use the provided tools when they help; inspect files before answering. "
    "Reply in the same language as the user."
)


def _run(agent: Agent, msg: Msg | None, session_id: str | None) -> int:
    """跑一次 reply；Ctrl+C 时保留已落盘的历史并告诉用户怎么续跑。"""
    try:
        reply = asyncio.run(agent.reply(msg))
    except KeyboardInterrupt:
        if session_id:
            print(
                f"\n已中断，历史已保存。用 `yoyo-agent --session {session_id}` 续跑。",
                file=sys.stderr,
            )
        else:
            print("\n已中断。", file=sys.stderr)
        return 130
    print(reply.text)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="yoyo-agent",
        description="A minimal, extensible Python agent harness.",
    )
    parser.add_argument("-V", "--version", action="version", version=f"yoyo-agent {__version__}")
    parser.add_argument(
        "--session",
        metavar="ID",
        help="会话 ID：历史读写 .yoyo/sessions/<ID>.jsonl；不带任务时表示续跑上次未完成的回合",
    )
    parser.add_argument(
        "--plugin",
        action="append",
        default=[],
        metavar="NAME_OR_PATH",
        help="加载插件，可重复：先当文件/目录路径，找不到再去 ./plugins/<NAME>.py 找",
    )
    parser.add_argument("task", nargs="*", help="要交给 agent 的任务")
    args = parser.parse_args(argv)

    if not args.task and not args.session:
        parser.print_help()
        return 0

    load_dotenv()
    api_key = os.environ.get("LLM_API_KEY")
    if not api_key:
        print("缺少 LLM_API_KEY：请把 .env.example 复制为 .env 并填入你的 key", file=sys.stderr)
        return 1

    # 插件：工具并进 Toolkit，说明追加到 system prompt（核心代码一行不改）
    plugins = [load_plugin(spec) for spec in args.plugin]

    model = DeepSeekChatModel(
        credential=DeepSeekCredential(
            api_key=api_key,
            base_url=os.environ.get("LLM_BASE_URL", "https://api.deepseek.com"),
        ),
        model=os.environ.get("LLM_MODEL", "deepseek-chat"),
    )
    toolkit = Toolkit(tools=[Read(), Bash(), *(tool for p in plugins for tool in p.tools)])
    system_prompt = "\n\n".join(
        [SYSTEM_PROMPT, *(p.system_prompt for p in plugins if p.system_prompt)]
    )
    store = JsonlSessionStore() if args.session else None
    agent = Agent(
        name="yoyo",
        system_prompt=system_prompt,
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
    if task:
        return _run(agent, UserMsg("user", task), args.session)

    # 没给任务：只有存在未完成回合时才续跑
    if not agent.is_pending():
        print(
            f"会话 {args.session} 没有未完成的回合，请在命令后附加新任务。",
            file=sys.stderr,
        )
        return 1
    return _run(agent, None, args.session)


if __name__ == "__main__":
    raise SystemExit(main())
