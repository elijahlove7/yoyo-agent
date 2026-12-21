"""Bash 工具（对齐 AgentScope tool/_builtin/_bash.py 的最小版）。"""

from __future__ import annotations

import asyncio
from typing import Any

from .._base import ToolBase
from .._response import ToolResponse


class Bash(ToolBase):
    """在工作目录下执行 shell 命令，返回 exit_code、stdout、stderr。"""

    name = "Bash"
    description = (
        "Run a shell command in the current working directory and return "
        "its exit code, stdout and stderr."
    )
    input_schema: dict[str, Any] = {
        "type": "object",
        "properties": {
            "command": {
                "type": "string",
                "description": "The shell command to run.",
            },
            "timeout": {
                "type": "number",
                "description": "Timeout in seconds (default 30).",
            },
        },
        "required": ["command"],
    }

    async def call(
        self,
        command: str,
        timeout: float = 30,
        **kwargs: Any,
    ) -> ToolResponse:
        try:
            proc = await asyncio.create_subprocess_shell(
                command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
        except OSError as e:
            return ToolResponse(content=f"启动命令失败: {e}", is_error=True)

        try:
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=timeout)
        except asyncio.TimeoutError:
            proc.kill()
            await proc.wait()
            return ToolResponse(content=f"命令执行超时（{timeout} 秒）: {command}", is_error=True)

        out = stdout.decode(errors="replace")
        err = stderr.decode(errors="replace")
        text = f"exit_code: {proc.returncode}\nstdout:/n{out}"
        if err:
            text += f"\nstderr:/n{err}"
        return ToolResponse(content=text, is_error=proc.returncode != 0)
