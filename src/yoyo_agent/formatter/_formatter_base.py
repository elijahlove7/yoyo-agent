"""格式化器基类（对齐 AgentScope formatter/_formatter_base.py）。"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from ..message import Msg


class FormatterBase(ABC):
    """把内部 Msg 列表转成供应商 API 要求的消息列表。"""

    @abstractmethod
    async def format(self, msgs: list[Msg]) -> list[dict[str, Any]]:
        """子类实现：Msg -> API 消息字典列表。"""

    @staticmethod
    def assert_list_of_msgs(msgs: list[Msg]) -> None:
        """检查入参确实是 list[Msg]，早报错。"""
        if not isinstance(msgs, list):
            raise TypeError("Input must be a list of Msg objects.")
        for msg in msgs:
            if not isinstance(msg, Msg):
                raise TypeError(f"Expected Msg object, got {type(msg)} instead.")
