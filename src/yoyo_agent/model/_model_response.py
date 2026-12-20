"""模型响应的数据结构"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any, Literal

from .._utils._common import _generate_id, _generate_timestamp
from ..message import TextBlock, ToolCallBlock
from ._model_usage import ChatUsage

class FinishedReason(StrEnum):
    """模型回复为什么结束"""
    
    INTERRUPTED = "interrupted"
    COMPLETED = "completed"
    CONTENT_FILTER = "content_filter"
    LENGTH = "length"

@dataclass
class ChatResponse:
    """一次模型调用的响应，内容是若干内容块"""
    
    content: list[TextBlock | ToolCallBlock]
    is_last: bool
    id: str = field(default_factory = _generate_id)
    created_at: str = field(default_factory = _generate_timestamp)
    type: Literal["chat_response"] = "chat_response"
    usage: ChatUsage | None = None
    finished_reason: FinishedReason = FinishedReason.COMPLETED
    metadata: dict[str, Any] = field(default_factory = dict)
    