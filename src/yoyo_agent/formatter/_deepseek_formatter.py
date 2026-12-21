"""DeepSeek 格式化器（对齐 AgentScope formatter/_deepseek_formatter.py）。"""

from __future__ import annotations

from typing import Any

from ..message import Msg, TextBlock, ToolCallBlock, ToolResultBlock
from ._formatter_base import FormatterBase


class DeepSeekChatFormatter(FormatterBase):
    """把 Msg 列表转成 DeepSeek/OpenAI 兼容的 messages 格式。"""

    async def format(self, msgs: list[Msg]) -> list[dict[str, Any]]:
        self.assert_list_of_msgs(msgs)
        messages: list[dict[str, Any]] = []
        for msg in msgs:
            text_blocks: list[str] = []
            tool_calls: list[dict[str, Any]] = []

            for block in msg.content:
                if isinstance(block, TextBlock):
                    text_blocks.append(block.text)

                elif isinstance(block, ToolCallBlock):
                    tool_calls.append(
                        {
                            "id": block.id,
                            "type": "function",
                            "function": {
                                "name": block.name,
                                "arguments": block.input,
                            },
                        }
                    )

                elif isinstance(block, ToolResultBlock):
                    if text_blocks or tool_calls:
                        messages.append(
                            self._build_message(msg.role, text_blocks, tool_calls)
                        )
                        text_blocks, tool_calls = [], []
                    messages.append(
                        {
                            "role": "tool",
                            "tool_call_id": block.id,
                            "content": block.output,
                            "name": block.name,
                        }
                    )

            if text_blocks or tool_calls:
                messages.append(self._build_message(msg.role, text_blocks, tool_calls))

        return messages

    @staticmethod
    def _build_message(
        role: str,
        text_blocks: list[str],
        tool_calls: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """把累积的文本和 tool_calls 组装成一条 API 消息。"""
        content = "\n".join(text_blocks) if text_blocks else (None if tool_calls else "")
        message: dict[str, Any] = {"role": role, "content": content}
        if tool_calls:
            message["tool_calls"] = tool_calls
        return message
