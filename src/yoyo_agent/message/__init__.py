"""消息模块：统一的 Msg、内容块与三种快捷构造"""

from ._base import AssistantMsg, Msg, SystemMsg, UserMsg
from ._block import ContentBlock, TextBlock, ToolCallBlock, ToolResultBlock

__all__ = [
    "Msg",
    "SystemMsg",
    "UserMsg",
    "AssistantMsg",
    "ContentBlock",
    "TextBlock",
    "ToolCallBlock",
    "ToolResultBlock",
]