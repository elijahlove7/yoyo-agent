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

    def is_pending(self) -> bool:
        """最后一个回合是否没跑完：历史末尾停在用户消息、工具调用或工具结果上。

        判定与 reply() 的退出条件互为镜像：reply 只在模型返回“不含工具调用的回答”时结束，
        所以历史末尾如果是一条既没有 ToolCallBlock 也没有 ToolResultBlock 的 assistant 消息，
        说明回合已正常结束；其余情况（user / 带工具块）都算未完成，可续跑。
        """
        for msg in reversed(self.memory):
            if msg.role == "system":
                continue
            has_tool_block = any(
                isinstance(b, (ToolCallBlock, ToolResultBlock)) for b in msg.content
            )
            if has_tool_block:
                return True
            return msg.role != "assistant"
        return False

    def load_state_dict(self, state: dict[str, Any]) -> None:
        """用导出的状态替换对话历史，并修好“断在半路”的历史。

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
        self._repair_tool_calls()

    def _repair_tool_calls(self) -> None:
        """补上中断时丢失的工具结果，避免历史里出现“悬空的工具调用”。

        只补错误结果，不自动重跑工具：Bash 可能有副作用，是否重试由模型自己决定。
        补的那条也会走 _record，所以同样落盘。
        """
        call_idx = -1
        call_msg: Msg | None = None
        for i, msg in enumerate(self.memory):
            if any(isinstance(b, ToolCallBlock) for b in msg.content):
                call_idx, call_msg = i, msg
        if call_msg is None or not self.is_pending():
            return

        answered = {
            b.id
            for msg in self.memory[call_idx + 1 :]
            for b in msg.content
            if isinstance(b, ToolResultBlock)
        }
        missing = [
            b
            for b in call_msg.content
            if isinstance(b, ToolCallBlock) and b.id not in answered
        ]
        if not missing:
            return

        self._record(
            AssistantMsg(
                self.name,
                [
                    ToolResultBlock(
                        id=call.id,
                        name=call.name,
                        output="工具调用被中断，没有拿到结果。需要的话请重新调用。",
                        is_error=True,
                    )
                    for call in missing
                ],
            )
        )

    async def reply(self, msg: Msg | None = None) -> Msg:
        """接收用户消息，循环直到模型给出不含工具调用的回答，返回这条回答。

        msg 为 None 时表示“续跑”：不追加新消息，直接接着当前历史继续跑。
        """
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
