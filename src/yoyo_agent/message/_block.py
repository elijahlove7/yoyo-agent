"""消息内容的构建块（content blocks）"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class TextBlock:
    """一段文本"""

    text: str

    def to_dict(self) -> dict[str, Any]:
        return {"type": "text", "text": self.text}


@dataclass
class ToolCallBlock:
    """模型请求调用某个工具"""

    id: str
    name: str
    input: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "type": "tool_call",
            "id": self.id,
            "name": self.name,
            "input": self.input,
        }


@dataclass
class ToolResultBlock:
    """工具执行的结果，准备回灌给模型"""

    id: str
    name: str
    output: str = ""
    is_error: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "type": "tool_result",
            "id": self.id,
            "name": self.name,
            "output": self.output,
            "is_error": self.is_error,
        }


ContentBlock = TextBlock | ToolCallBlock | ToolResultBlock

# 以后新增一种块（图片、思考、……）：写一个 dataclass + to_dict，再在这里登记一行即可，
# 存取格式自动跟上，存储层不用改。
_BLOCK_TYPES: dict[str, type] = {
    "text": TextBlock,
    "tool_call": ToolCallBlock,
    "tool_result": ToolResultBlock,
}


def block_from_dict(data: dict[str, Any]) -> ContentBlock:
    """把 to_dict() 产出的 dict 还原成对应的块。"""
    block_type = data.get("type")
    cls = _BLOCK_TYPES.get(block_type)
    if cls is None:
        raise ValueError(f"未知的内容块类型: {block_type!r}")
    fields = {k: v for k, v in data.items() if k != "type"}
    return cls(**fields)
