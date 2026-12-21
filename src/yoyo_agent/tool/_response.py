"""工具执行结果（对齐 AgentScope tool/_response.py 的最小版）。"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class ToolResponse:
    """工具执行完成后的结果。"""

    content: str = ""
    is_error: bool = False
