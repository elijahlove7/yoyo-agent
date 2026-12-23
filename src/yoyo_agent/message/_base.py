"""统一的消息结构：Msg 及三种快捷构造（对齐 AgentScope 2.x）。"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from ._block import ContentBlock, TextBlock, block_from_dict


@dataclass
class Msg:
    """一条消息：name + 内容块列表 + role。内部统一格式，与各家 API 无关。"""

    name: str
    content: list[ContentBlock]
    role: str

    @property
    def text(self) -> str:
        """把所有 TextBlock 拼成纯文本，方便打印和调试。"""
        return "".join(b.text for b in self.content if isinstance(b, TextBlock))

    def to_dict(self) -> dict[str, Any]:
        """导出成纯 dict（只含 str / int / bool / list / dict），可直接 json.dumps。"""
        return {
            "name": self.name,
            "role": self.role,
            "content": [b.to_dict() for b in self.content],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Msg:
        """to_dict() 的逆操作：每个块、每个字段原样还原，不丢信息。"""
        return cls(
            name=data["name"],
            role=data["role"],
            content=[block_from_dict(b) for b in data["content"]],
        )


def _to_blocks(content: str | list[ContentBlock]) -> list[ContentBlock]:
    """字符串包成 TextBlock；块列表原样返回；单个块直接报错。"""
    if isinstance(content, str):
        return [TextBlock(text=content)]
    if isinstance(content, ContentBlock):
        raise TypeError("收到单个内容块，请写成 content=[block]")
    return content


def SystemMsg(name: str, content: str | list[ContentBlock]) -> Msg:
    return Msg(name=name, content=_to_blocks(content), role="system")


def UserMsg(name: str, content: str | list[ContentBlock]) -> Msg:
    return Msg(name=name, content=_to_blocks(content), role="user")


def AssistantMsg(name: str, content: str | list[ContentBlock]) -> Msg:
    return Msg(name=name, content=_to_blocks(content), role="assistant")
