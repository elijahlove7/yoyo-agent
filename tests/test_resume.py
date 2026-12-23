import asyncio

import pytest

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
from yoyo_agent.tool import Bash, Toolkit


class ScriptedModel(ChatModelBase):
    """按脚本依次返回响应；脚本里放 Exception 就抛出，模拟中途失败。"""

    def __init__(self, script: list) -> None:
        super().__init__(credential=DeepSeekCredential(api_key="test"), model="fake")
        self.script = list(script)
        self.seen: list[list[Msg]] = []

    async def _call_api(self, model_name, messages, tools=None, tool_choice=None, **kwargs):
        self.seen.append(list(messages))
        item = self.script.pop(0)
        if isinstance(item, Exception):
            raise item
        return ChatResponse(content=list(item), is_last=True)


def test_is_pending_tracks_turn_state() -> None:
    agent = Agent(name="yoyo", system_prompt="P", model=ScriptedModel([]), toolkit=Toolkit())
    assert agent.is_pending() is False

    agent.memory.append(UserMsg("user", "干活"))
    assert agent.is_pending() is True

    agent.memory.append(AssistantMsg("yoyo", [ToolCallBlock(id="c1", name="Bash", input="{}")]))
    assert agent.is_pending() is True

    agent.memory.append(AssistantMsg("yoyo", [ToolResultBlock(id="c1", name="Bash", output="ok")]))
    assert agent.is_pending() is True

    agent.memory.append(AssistantMsg("yoyo", [TextBlock("做完了")]))
    assert agent.is_pending() is False


def test_load_repairs_interrupted_tool_call(tmp_path) -> None:
    store = JsonlSessionStore(tmp_path)

    # 模拟断点：模型发了两个工具调用，只来得及写回第一个结果，进程就没了
    store.append("s1", UserMsg("user", "跑两个命令"))
    store.append(
        "s1",
        AssistantMsg(
            "yoyo",
            [
                ToolCallBlock(id="c1", name="Bash", input='{"command": "echo a"}'),
                ToolCallBlock(id="c2", name="Bash", input='{"command": "echo b"}'),
            ],
        ),
    )
    store.append("s1", AssistantMsg("yoyo", [ToolResultBlock(id="c1", name="Bash", output="a")]))

    model = ScriptedModel([[TextBlock("完成")]])
    agent = Agent(
        name="yoyo",
        system_prompt="P",
        model=model,
        toolkit=Toolkit(tools=[Bash()]),
        session_id="s1",
        store=store,
    )
    agent.load_state_dict({"memory": store.load("s1")})

    results = [b for m in agent.memory for b in m.content if isinstance(b, ToolResultBlock)]
    assert [(r.id, r.is_error) for r in results] == [("c1", False), ("c2", True)]
    # 补的那条也落盘了，并且回合仍处于未完成状态，等模型继续
    persisted = [b for m in store.load("s1") for b in m.content if isinstance(b, ToolResultBlock)]
    assert [(r.id, r.is_error) for r in persisted] == [("c1", False), ("c2", True)]
    assert agent.is_pending() is True

    reply = asyncio.run(agent.reply())
    assert reply.text == "完成"
    assert agent.is_pending() is False


def test_resume_after_failure_continues_same_turn(tmp_path) -> None:
    store = JsonlSessionStore(tmp_path)

    # 第一轮：模型先调了 Bash，回灌结果后第二次调模型失败（模拟网络断了）
    failing = ScriptedModel(
        [
            [ToolCallBlock(id="c1", name="Bash", input='{"command": "echo hi"}')],
            RuntimeError("网络断了"),
        ]
    )
    agent = Agent(
        name="yoyo",
        system_prompt="P",
        model=failing,
        toolkit=Toolkit(tools=[Bash()]),
        session_id="s1",
        store=store,
    )
    with pytest.raises(RuntimeError):
        asyncio.run(agent.reply(UserMsg("user", "说句话")))

    assert agent.is_pending() is True
    assert [m.role for m in store.load("s1")] == ["user", "assistant", "assistant"]

    # 第二轮：新进程，同一个会话，不带新任务，直接续跑
    model2 = ScriptedModel([[TextBlock("hi")]])
    agent2 = Agent(
        name="yoyo",
        system_prompt="P",
        model=model2,
        toolkit=Toolkit(tools=[Bash()]),
        session_id="s1",
        store=store,
    )
    agent2.load_state_dict({"memory": store.load("s1")})
    assert agent2.is_pending() is True

    reply = asyncio.run(agent2.reply())
    assert reply.text == "hi"
    assert agent2.is_pending() is False
    # 续跑时模型看到的是完整历史：system + user + tool_call + tool_result
    assert len(model2.seen[0]) == 4
    assert [m.role for m in store.load("s1")] == ["user", "assistant", "assistant", "assistant"]
