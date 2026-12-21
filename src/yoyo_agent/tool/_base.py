"""工具基类（对齐 AgentScope tool/_base.py 的最小版）。"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from ._response import ToolResponse


class ToolBase(ABC):
    """所有工具的基类：名字、描述、参数 JSON Schema 和异步 call。"""

    name: str
    description: str
    input_schema: dict[str, Any]

    @abstractmethod
    async def call(self, **kwargs: Any) -> ToolResponse:
        """执行工具，返回 ToolResponse。由子类实现。"""
