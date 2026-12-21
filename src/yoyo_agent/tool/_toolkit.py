"""工具注册与执行（对齐 AgentScope tool/_toolkit.py 的最小版）。"""

from __future__ import annotations

import json
from typing import Any

from ..message import ToolCallBlock
from ._base import ToolBase
from ._response import ToolResponse


class Toolkit:
    """负责：注册工具、导出 schema 给模型、按名字执行工具。"""

    def __init__(self, tools: list[ToolBase] | None = None) -> None:
        self.tools: dict[str, ToolBase] = {}
        for tool in tools or []:
            self.add_tool(tool)

    def add_tool(self, tool: ToolBase) -> None:
        if tool.name in self.tools:
            raise ValueError(f"工具名重复: {tool.name}")
        self.tools[tool.name] = tool

    def get_tool_schemas(self) -> list[dict[str, Any]]:
        """导出 OpenAI/DeepSeek 格式的工具定义列表。"""
        return [
            {
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": tool.input_schema,
                },
            }
            for tool in self.tools.values()
        ]

    async def call_tool(self, tool_call: ToolCallBlock) -> ToolResponse:
        """根据 ToolCallBlock 执行工具；错误统一转成 ToolResponse 回给模型。"""
        tool = self.tools.get(tool_call.name)
        if tool is None:
            return ToolResponse(
                content=f"ToolNotFoundError: 工具 '{tool_call.name}' 不存在。",
                is_error=True,
            )
        try:
            kwargs = json.loads(tool_call.input or "{}")
            if not isinstance(kwargs, dict):
                return ToolResponse(content="工具参数必须是 JSON 对象。", is_error=True)
            return await tool.call(**kwargs)
        except Exception as e:
            return ToolResponse(
                content=f"工具执行出错: {type(e).__name__}: {e}",
                is_error=True,
            )
