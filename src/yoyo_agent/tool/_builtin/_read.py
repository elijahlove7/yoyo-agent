"""Read 工具（对齐 AgentScope tool/_builtin/_read.py 的最小版）。"""

from __future__ import annotations

from typing import Any

from .._base import ToolBase
from .._response import ToolResponse


class Read(ToolBase):
    """读取文本文件，按行号返回内容。"""

    name = "Read"
    description = (
        "Read a text file and return its content with line numbers. "
        "Use this to inspect files in the workspace."
    )
    input_schema: dict[str, Any] = {
        "type": "object",
        "properties": {
            "file_path": {
                "type": "string",
                "description": "Path of the file to read (relative or absolute).",
            },
        },
        "required": ["file_path"],
    }

    async def call(self, file_path: str, **kwargs: Any) -> ToolResponse:
        try:
            with open(file_path, encoding="utf-8", errors="replace") as f:
                lines = f.readlines()
        except OSError as e:
            return ToolResponse(content=f"读取文件失败: {e}", is_error=True)

        numbered = [f"{i:>4}: {line.rstrip()}" for i, line in enumerate(lines, start=1)]
        return ToolResponse(content="\n".join(numbered))
