import asyncio

from yoyo_agent.agent import Agent
from yoyo_agent.credential import DeepSeekCredential
from yoyo_agent.message import (
    AssistantMsg,
    Msg,
    TextBlock,
    ToolCallBlock,
    ToolResultBlock,
    UserMsg,
)
from yoyo_agent.model import ChatModelBase, ChatResponse
from yoyo_agent.session import JsonlSessionStore
from yoyo_agent.tool import Toolkit


class EchoModel(ChatModelBase):
    """每次都直接回文本，并记下它看到的历史。"""

    def __init__(self) -> None:
        super().__init__(credential=DeepSeekCredential(api_key="test"), model="fake")
        self.seen: list[list[Msg]] = []

    async def _call_api(self, model_name, messages, tools=None, tool_choice=None, **kwargs):
        self.seen.append(list(messages))
        return ChatResponse(content=[TextBlock(f"收到 {len(messages)} 条")], is_last=True)


def test_msg_round_trip() -> None:
    msg = AssistantMsg(
        "yoyo",
        [
            TextBlock("想一下"),
            ToolCallBlock(id="c1", name="Read", input='{"file_path": "a.txt"}'),
            ToolResultBlock(id="c1", name="Read", output="hello", is_error=False),
        ],
    )
    assert Msg.from_dict(msg.to_dict()) == msg


def test_jsonl_store_append_and_load(tmp_path) -> None:
    store = JsonlSessionStore(tmp_path)
    assert store.load("s1") == []

    m1 = UserMsg("user", "你好")
    m2 = AssistantMsg("yoyo", "在的")
    store.append("s1", m1)
    store.append("s1", m2)
    assert store.load("s1") == [m1, m2]


def test_jsonl_store_skips_broken_tail(tmp_path) -> None:
    store = JsonlSessionStore(tmp_path)
    store.append("s1", UserMsg("user", "hi"))
    with store.path("s1").open("a", encoding="utf-8") as f:
        f.write('{"type": "msg", "msg": {"name": "user"')  # 模拟写到一半崩溃
    assert store.load("s1") == [UserMsg("user", "hi")]


def test_state_dict_round_trip_without_duplicate_system() -> None:
    agent = Agent(name="yoyo", system_prompt="系统提示", model=EchoModel(), toolkit=Toolkit())
    asyncio.run(agent.reply(UserMsg("user", "你好")))

    resumed = Agent(name="yoyo", system_prompt="系统提示", model=EchoModel(), toolkit=Toolkit())
    resumed.load_state_dict(agent.state_dict())

    assert resumed.memory == agent.memory
    assert sum(m.role == "system" for m in resumed.memory) == 1


def test_agent_persists_and_resumes_from_session(tmp_path) -> None:
    store = JsonlSessionStore(tmp_path)

    agent = Agent(
        name="yoyo",
        system_prompt="系统提示",
        model=EchoModel(),
        toolkit=Toolkit(),
        session_id="s1",
        store=store,
    )
    asyncio.run(agent.reply(UserMsg("user", "第一句")))
    # 落盘的是对话本身；system prompt 是配置，不落盘
    assert [m.role for m in store.load("s1")] == ["user", "assistant"]

    model2 = EchoModel()
    agent2 = Agent(
        name="yoyo",
        system_prompt="系统提示",
        model=model2,
        toolkit=Toolkit(),
        session_id="s1",
        store=store,
    )
    agent2.load_state_dict({"memory": store.load("s1")})
    assert [m.role for m in agent2.memory] == ["system", "user", "assistant"]

    asyncio.run(agent2.reply(UserMsg("user", "第二句")))
    assert [m.role for m in agent2.memory] == [
        "system",
        "user",
        "assistant",
        "user",
        "assistant",
    ]
    assert len(model2.seen[0]) == 4  # system + 第一句 + 回复 + 第二句
    assert [m.role for m in store.load("s1")] == ["user", "assistant", "user", "assistant"]
