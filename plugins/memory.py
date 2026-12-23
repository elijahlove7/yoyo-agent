"""记忆插件：让 yoyo 跨会话记住东西。

全部产物就是一个纯文本 markdown 文件（默认 .yoyo/memory/MEMORY.md）：
- 启动时把文件内容注入 system prompt（太长只放前面一段，并告诉模型用 Read 看全文）；
- 给模型两个工具：Remember（追加一条）、Forget（删掉包含关键词的条目）；
- 文件是普通文本，人可以随时打开看、改、删，模型也能用 Read 读。
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from yoyo_agent.plugin import Plugin
from yoyo_agent.tool import ToolBase, ToolResponse

DEFAULT_MEMORY_FILE = Path(".yoyo/memory/MEMORY.md")
MAX_PROMPT_CHARS = 20_000


def _one_line(text: str) -> str:
    """把换行/连续空白压成单个空格：一条记忆就是一行。"""
    return " ".join(text.split())


class MemoryFile:
    """一个 markdown 文件就是一整份长期记忆，一行一条。"""

    def __init__(self, path: Path) -> None:
        self.path = path

    def read(self) -> str:
        if not self.path.exists():
            return ""
        return self.path.read_text(encoding="utf-8")

    def append(self, content: str) -> bool:
        """追加一条；内容完全相同的条目已存在就不重复写。返回是否真的写了。"""
        line = "- " + _one_line(content)
        text = self.read()
        if line in text.splitlines():
            return False
        self.path.parent.mkdir(parents=True, exist_ok=True)
        sep = "\n" if text and not text.endswith("\n") else ""
        with self.path.open("a", encoding="utf-8") as f:
            f.write(sep + line + "\n")
        return True

    def forget(self, keyword: str) -> list[str]:
        """删掉包含 keyword 的条目，返回被删掉的条目。"""
        text = self.read()
        if not text:
            return []
        kept: list[str] = []
        removed: list[str] = []
        for line in text.splitlines():
            if keyword and keyword in line:
                removed.append(line[2:] if line.startswith("- ") else line)
            else:
                kept.append(line)
        if removed:
            new_text = "\n".join(kept).strip("\n")
            self.path.write_text(new_text + "\n" if new_text else "", encoding="utf-8")
        return removed


class Remember(ToolBase):
    """让模型自己决定记什么、什么时候记。"""

    name = "Remember"
    description = (
        "把一条值得跨会话记住的信息写入长期记忆文件。适合记：用户的身份/偏好/目标、"
        "用户对你的纠正、项目约定和已经定下的决定。不适合记：代码或文件里能直接看出来的、"
        "一次性的临时信息。一条只记一件事，写成单独看也能懂的一句话。"
    )
    input_schema: dict[str, Any] = {
        "type": "object",
        "properties": {
            "content": {"type": "string", "description": "要记住的那一句话"},
        },
        "required": ["content"],
    }

    def __init__(self, memory: MemoryFile) -> None:
        self.memory = memory

    async def call(self, content: str, **kwargs: Any) -> ToolResponse:
        content = content.strip()
        if not content:
            return ToolResponse(content="content 不能为空。", is_error=True)
        written = self.memory.append(content)
        if not written:
            return ToolResponse(content=f"记忆里已经有这一条了，没有重复写入：{content}")
        return ToolResponse(content=f"已记住：{content}（记忆文件：{self.memory.path}）")


class Forget(ToolBase):
    """删掉过时/说错的记忆。"""

    name = "Forget"
    description = (
        "从长期记忆文件里删除包含指定关键词的条目。用户说“忘掉某件事”、"
        "或者某条记忆已经过时/说错了的时候使用。关键词尽量具体，避免误删。"
    )
    input_schema: dict[str, Any] = {
        "type": "object",
        "properties": {
            "keyword": {
                "type": "string",
                "description": "要删掉的条目里包含的关键词",
            },
        },
        "required": ["keyword"],
    }

    def __init__(self, memory: MemoryFile) -> None:
        self.memory = memory

    async def call(self, keyword: str, **kwargs: Any) -> ToolResponse:
        keyword = keyword.strip()
        if not keyword:
            return ToolResponse(content="keyword 不能为空。", is_error=True)
        removed = self.memory.forget(keyword)
        if not removed:
            return ToolResponse(content=f"没有找到包含 {keyword!r} 的记忆条目。")
        listing = "\n".join(f"- {item}" for item in removed)
        return ToolResponse(content=f"已删除 {len(removed)} 条：\n{listing}")


def _render_system_prompt(memory_text: str, path: Path, max_chars: int) -> str:
    shown = memory_text.strip()
    if len(shown) > max_chars:
        shown = shown[:max_chars] + f"\n…（内容太长已截断，完整内容请用 Read 查看 {path}）"
    if not shown:
        shown = "（现在还是空的）"
    return f"""## 长期记忆

你有一份跨会话的长期记忆文件：{path}
每次新会话开始时，它当前的内容会附在下面；需要更早/完整的内容时，可以直接用 Read 读这个文件。

<memory>
{shown}
</memory>

什么时候调用 Remember：
- 用户对你说“记住……”时，必须先调用 Remember 把内容写下来，再回复用户（即使用户说“只回复收到”，也不能省掉这一步）；
- 用户纠正你、给你定下以后都要遵守的规矩；
- 你们一起做了决定、定了计划，下次会话还应该知道。
不要记：代码或文件里已经能直接看到的事实、一次性的临时信息。
一条只记一件事，写成单独看也能懂的一句话。用户说“忘掉……”或某条记忆过时了，用 Forget 删掉。"""


def build_plugin(
    memory_file: str | Path | None = None,
    max_prompt_chars: int = MAX_PROMPT_CHARS,
) -> Plugin:
    path = Path(
        memory_file or os.environ.get("YOYO_MEMORY_FILE") or DEFAULT_MEMORY_FILE
    ).resolve()
    memory = MemoryFile(path)
    return Plugin(
        name="memory",
        tools=[Remember(memory), Forget(memory)],
        system_prompt=_render_system_prompt(memory.read(), path, max_prompt_chars),
    )
