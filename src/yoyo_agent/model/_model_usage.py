"""模型调用量统计"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

@dataclass
class ChatUsage:
    """一次模型调用的用量统计"""

    input_tokens: int
    output_tokens: int
    time: float
    cache_creation_input_tokens: int = 0
    cache_input_tokens: int = 0
    type: Literal["chat"] = "chat"
    metadata: dict[str, Any] | None = None
    