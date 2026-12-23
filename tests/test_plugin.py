import asyncio
from pathlib import Path

import pytest

from yoyo_agent.plugin import Plugin, load_plugin
from yoyo_agent.tool import ToolBase

REPO_ROOT = Path(__file__).resolve().parents[1]
MEMORY_PLUGIN = str(REPO_ROOT / "plugins" / "memory.py")


def _tools(plugin: Plugin) -> dict[str, ToolBase]:
    return {tool.name: tool for tool in plugin.tools}


def test_load_plugin_by_name() -> None:
    plugin = load_plugin("memory")
    assert isinstance(plugin, Plugin)
    assert plugin.name == "memory"
    assert {t.name for t in plugin.tools} == {"Remember", "Forget"}
    assert "长期记忆" in plugin.system_prompt


def test_load_plugin_unknown_raises() -> None:
    with pytest.raises(FileNotFoundError):
        load_plugin("no_such_plugin_xyz")


def test_remember_appends_one_line_and_dedupes(monkeypatch, tmp_path) -> None:
    monkeypatch.chdir(tmp_path)
    plugin = load_plugin(MEMORY_PLUGIN)
    remember = _tools(plugin)["Remember"]

    r1 = asyncio.run(remember.call(content="用户叫小明"))
    assert not r1.is_error
    r2 = asyncio.run(remember.call(content="用户叫小明"))
    assert "已经" in r2.content  # 没重复写

    memory_file = tmp_path / ".yoyo" / "memory" / "MEMORY.md"
    assert memory_file.read_text(encoding="utf-8").splitlines() == ["- 用户叫小明"]


def test_forget_removes_only_matching_lines(monkeypatch, tmp_path) -> None:
    monkeypatch.chdir(tmp_path)
    plugin = load_plugin(MEMORY_PLUGIN)
    tools = _tools(plugin)
    asyncio.run(tools["Remember"].call(content="用户叫小明"))
    asyncio.run(tools["Remember"].call(content="用户喜欢黑色幽默"))
    asyncio.run(tools["Remember"].call(content="   "))  # 空内容不写

    r = asyncio.run(tools["Forget"].call(keyword="小明"))
    assert "已删除 1 条" in r.content
    assert "小明" in r.content

    memory_file = tmp_path / ".yoyo" / "memory" / "MEMORY.md"
    assert memory_file.read_text(encoding="utf-8").splitlines() == ["- 用户喜欢黑色幽默"]

    r2 = asyncio.run(tools["Forget"].call(keyword="不存在的词"))
    assert "没有找到" in r2.content


def test_new_session_prompt_includes_existing_memory(monkeypatch, tmp_path) -> None:
    monkeypatch.chdir(tmp_path)
    first = load_plugin(MEMORY_PLUGIN)
    asyncio.run(_tools(first)["Remember"].call(content="用户叫小明"))
    asyncio.run(_tools(first)["Remember"].call(content="项目叫 yoyo-agent"))

    # 新会话 = 重新加载插件；之前的记忆应该出现在新的 system prompt 里
    second = load_plugin(MEMORY_PLUGIN)
    assert "用户叫小明" in second.system_prompt
    assert "项目叫 yoyo-agent" in second.system_prompt


def test_huge_memory_is_truncated_in_prompt_but_stays_on_disk(monkeypatch, tmp_path) -> None:
    monkeypatch.chdir(tmp_path)
    memory_file = tmp_path / ".yoyo" / "memory" / "MEMORY.md"
    memory_file.parent.mkdir(parents=True)
    long_line = "- " + "很长的一条记忆" * 4000 + "\n"
    memory_file.write_text(long_line, encoding="utf-8")

    plugin = load_plugin(MEMORY_PLUGIN)
    assert "已截断" in plugin.system_prompt
    assert len(plugin.system_prompt) < 25_000
    # 完整内容还在磁盘上，模型可以自己 Read 看全文
    assert memory_file.read_text(encoding="utf-8") == long_line
