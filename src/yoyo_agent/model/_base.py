"""模型基类"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from ..credential import CredentialBase
from ..message import Msg
from ._model_response import ChatResponse


class ChatModelBase(ABC):
    """所有聊天模型的基类：统一入口 __call__，子类只实现 _call_api"""

    def __init__(
        self,
        credential: CredentialBase,
        model: str,
        stream: bool = False,
        max_retries: int = 3,
        retry_delay: float = 1.0,
        context_size: int = 65536,
    ) -> None:
        self.credential = credential
        self.model = model
        self.stream = stream
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        self.context_size = context_size

    async def __call__(
        self,
        messages: list[Msg],
        tools: list[dict] | None = None,
        tool_choice: str | None = None,
        **kwargs: Any,
    ) -> ChatResponse:
        """对外统一入口，子类只需要实现_call_api"""
        return await self._call_api(
            model_name = self.model,
            messages = messages,
            tools = tools,
            tool_choice = tool_choice,
            **kwargs,
        )

    @abstractmethod
    async def _call_api(
        self,
        model_name: str,
        messages: list[Msg],
        tools: list[dict] | None = None,
        tool_choice: str | None = None,
        **kwargs: Any,
    ) -> ChatResponse:    
        """真正调用供应商 API，由子类实现"""
