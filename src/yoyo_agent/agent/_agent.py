"""Agent：最小 ReAct 循环（对齐 AgentScope agent/_agent.py 的最小版）。"""

from __future__ import annotations

from typing import Any

from ..message import AssistantMsg, Msg, SystemMsg, ToolCallBlock, ToolResultBlock
from ..model import ChatModelBase
from ..session import SessionStore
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
        session_id: str | None = None,
        store: SessionStore | None = None,
    ) -> None:
        self.name = name
        self.system_prompt = system_prompt
        self.model = model
        self.toolkit = toolkit
        self.max_iters = max_iters
        self.session_id = session_id
        self.store = store
        self.memory: list[Msg] = []
        if system_prompt:
            self.memory.append(SystemMsg("system", system_prompt))

    def _record(self, msg: Msg) -> None:
        """唯一的写入口：进内存，同时（配了会话存储时）追加落盘。"""
        self.memory.append(msg)
        if self.store is not None and self.session_id is not None:
            self.store.append(self.session_id, msg)

    def state_dict(self) -> dict[str, Any]:
        """导出运行期状态。目前状态就是对话历史；配置（名字、模型、工具、system prompt）不算状态。"""
        return {"memory": [msg.to_dict() for msg in self.memory]}

    def load_state_dict(self, state: dict[str, Any]) -> None:
        """用导出的状态替换对话历史。

        system prompt 属于配置，以当前构造时传入的为准：历史里的 system 消息全部丢掉，
        需要的话在开头补一条，保证恢复后不会出现两条 system。
        """
        memory = [
            Msg.from_dict(item) if isinstance(item, dict) else item
            for item in state.get("memory", [])
        ]
        memory = [m for m in memory if m.role != "system"]
        if self.system_prompt:
            memory.insert(0, SystemMsg("system", self.system_prompt))
        self.memory = memory

    async def reply(self, msg: Msg | None = None) -> Msg:
        """接收用户消息，循环直到模型给出不含工具调用的回答，返回这条回答。"""
        if msg is not None:
            self._record(msg)

        tools = self.toolkit.get_tool_schemas() or None

        for _ in range(self.max_iters):
            response = await self.model(self.memory, tools=tools)
            assistant_msg = AssistantMsg(self.name, list(response.content))
            self._record(assistant_msg)

            tool_calls = [b for b in response.content if isinstance(b, ToolCallBlock)]
            if not tool_calls:
                return assistant_msg

            for call in tool_calls:
                result = await self.toolkit.call_tool(call)
                self._record(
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
