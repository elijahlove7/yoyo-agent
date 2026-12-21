"""DeepSeek 聊天模型（对齐 AgentScope model/_deepseek/_model.py）。"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from openai import AsyncOpenAI

from .._base import ChatModelBase
from .._model_response import ChatResponse, FinishedReason
from .._model_usage import ChatUsage
from ...credential import DeepSeekCredential
from ...formatter import DeepSeekChatFormatter, FormatterBase
from ...message import Msg, TextBlock, ToolCallBlock

_FINISH_REASON_MAP: dict[str, FinishedReason] = {
    "stop": FinishedReason.COMPLETED,
    "tool_calls": FinishedReason.COMPLETED,
    "length": FinishedReason.LENGTH,
    "content_filter": FinishedReason.CONTENT_FILTER,
}


class DeepSeekChatModel(ChatModelBase):
    """通过 OpenAI 兼容接口调用 DeepSeek 的聊天模型。"""

    def __init__(
        self,
        credential: DeepSeekCredential,
        model: str = "deepseek-chat",
        stream: bool = False,
        max_retries: int = 3,
        retry_delay: float = 1.0,
        context_size: int = 65536,
        formatter: FormatterBase | None = None,
    ) -> None:
        super().__init__(
            credential=credential,
            model=model,
            stream=stream,
            max_retries=max_retries,
            retry_delay=retry_delay,
            context_size=context_size,
        )
        self.formatter = formatter or DeepSeekChatFormatter()
        self.client = AsyncOpenAI(
            api_key=credential.api_key,
            base_url=credential.base_url,
        )

    async def _call_api(
        self,
        model_name: str,
        messages: list[Msg],
        tools: list[dict] | None = None,
        tool_choice: str | None = None,
        **kwargs: Any,
    ) -> ChatResponse:
        """Msg 交给 formatter 翻译 -> 调 DeepSeek -> 解析回 ChatResponse。"""
        formatted_messages = await self.formatter.format(messages)
        request: dict[str, Any] = {
            "model": model_name,
            "messages": formatted_messages,
        }
        if tools:
            request["tools"] = tools
        if tool_choice is not None:
            request["tool_choice"] = tool_choice
        request.update(kwargs)

        start = datetime.now(timezone.utc)
        response = await self.client.chat.completions.create(**request)
        return self._parse_completion_response(start, response)

    def _parse_completion_response(
        self,
        start: datetime,
        response: Any,
    ) -> ChatResponse:
        """把 DeepSeek 的非流式响应解析成 ChatResponse。"""
        choice = response.choices[0]
        message = choice.message

        content: list[TextBlock | ToolCallBlock] = []
        if message.content:
            content.append(TextBlock(text=message.content))
        for tool_call in message.tool_calls or []:
            content.append(
                ToolCallBlock(
                    id=tool_call.id,
                    name=tool_call.function.name,
                    input=tool_call.function.arguments,
                )
            )

        usage = None
        if response.usage:
            u = response.usage
            usage = ChatUsage(
                input_tokens=u.prompt_tokens or 0,
                output_tokens=u.completion_tokens or 0,
                time=(datetime.now(timezone.utc) - start).total_seconds(),
                cache_input_tokens=getattr(u, "prompt_cache_hit_tokens", 0) or 0,
            )

        return ChatResponse(
            content=content,
            is_last=True,
            usage=usage,
            finished_reason=_FINISH_REASON_MAP.get(
                choice.finish_reason or "",
                FinishedReason.COMPLETED,
            ),
        )
