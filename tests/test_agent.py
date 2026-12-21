import asyncio

from yoyo_agent.agent import Agent
from yoyo_agent.credential import DeepSeekCredential
from yoyo_agent.message import TextBlock, ToolCallBlock, ToolResultBlock, UserMsg
from yoyo_agent.model import ChatModelBase, ChatResponse
from yoyo_agent.tool import Read, Toolkit


class FakeModel(ChatModelBase):
    """第一次返回 Read 工具调用，第二次返回最终文本。"""

    def __init__(self) -> None:
        super().__init__(credential=DeepSeekCredential(api_key="test"), model="fake")
        self.calls = 0
        self.seen_tools: list[dict] | None = None

    async def _call_api(self, model_name, messages, tools=None, tool_choice=None, **kwargs):
        self.calls += 1
        self.seen_tools = tools
        if self.calls == 1:
            return ChatResponse(
                content=[
                    ToolCallBlock(
                        id="call_1",
                        name="Read",
                        input='{"file_path": "README.md"}',
                    )
                ],
                is_last=True,
            )
        return ChatResponse(content=[TextBlock("读到了 README")], is_last=True)


def test_agent_runs_tool_loop() -> None:
    model = FakeModel()
    agent = Agent(
        name="yoyo",
        system_prompt="你是测试助手",
        model=model,
        toolkit=Toolkit(tools=[Read()]),
    )
    reply = asyncio.run(agent.reply(UserMsg("user", "看看 README")))
    assert reply.text == "读到了 README"
    assert model.calls == 2
    assert model.seen_tools and model.seen_tools[0]["function"]["name"] == "Read"
    assert [m.role for m in agent.memory] == [
        "system",
        "user",
        "assistant",
        "assistant",
        "assistant",
    ]
    tool_results = [
        b for m in agent.memory for b in m.content if isinstance(b, ToolResultBlock)
    ]
    assert len(tool_results) == 1 and "yoyo-agent" in tool_results[0].output
