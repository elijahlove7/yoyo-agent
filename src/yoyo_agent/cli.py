"""yoyo-agent CLI 入口（占位，agent loop 在 v0.1 实现）。"""

from __future__ import annotations

import argparse

from . import __version__


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="yoyo-agent",
        description="A minimal, extensible Python agent harness.",
    )
    parser.add_argument("-V", "--version", action="version", version=f"yoyo-agent {__version__}")
    parser.add_argument("task", nargs="*", help="要交给 agent 的任务（待实现）")
    args = parser.parse_args(argv)

    if not args.task:
        parser.print_help()
        return 0

    print("yoyo-agent: agent loop 尚未实现（v0.1 TODO）")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
