"""Agent：最小 ReAct 循环（对齐 AgentScope agent/_agent.py 的最小版）。"""

from __future__ import annotations

from ..message import AssistantMsg, Msg, SystemMsg, ToolCallBlock, ToolResultBlock
from ..model import ChatModelBase
from ..tool import Toolkit


class Agent:
    """组装 system prompt + 模型 + 工具集，跑“调模型 -> 执行工具 -> 回灌”循环。"""

    def __init__(
        self,
        name: str,
        system_prompt: str,
        model: ChatModelBase,
        toolkit: Toolkit,
        max_iters: int = 10,
    ) -> None:
        self.name = name
        self.system_prompt = system_prompt
        self.model = model
        self.toolkit = toolkit
        self.max_iters = max_iters
        self.memory: list[Msg] = []
        if system_prompt:
            self.memory.append(SystemMsg("system", system_prompt))

    async def reply(self, msg: Msg | None = None) -> Msg:
        """接收用户消息，循环直到模型给出不含工具调用的回答，返回这条回答。"""
        if msg is not None:
            self.memory.append(msg)

        tools = self.toolkit.get_tool_schemas() or None

        for _ in range(self.max_iters):
            response = await self.model(self.memory, tools=tools)
            assistant_msg = AssistantMsg(self.name, list(response.content))
            self.memory.append(assistant_msg)

            tool_calls = [b for b in response.content if isinstance(b, ToolCallBlock)]
            if not tool_calls:
                return assistant_msg

            for call in tool_calls:
                result = await self.toolkit.call_tool(call)
                self.memory.append(
                    AssistantMsg(
                        self.name,
                        [
                            ToolResultBlock(
                                id=call.id,
                                name=call.name,
                                output=result.content,
                                is_error=result.is_error,
                            )
                        ],
                    )
                )

        raise RuntimeError(f"超过最大步数 {self.max_iters}，模型仍未给出最终回答")
