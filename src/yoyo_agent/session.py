"""会话持久化：每条 Msg 按行追加到磁盘，可回放、可续跑。

只负责“存”，不裁剪、不摘要、不改写——上下文怎么用是上层的事。
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Protocol, runtime_checkable

from ._utils._common import _generate_timestamp
from .message import Msg

DEFAULT_SESSION_DIR = Path(".yoyo/sessions")


@runtime_checkable
class SessionStore(Protocol):
    """会话存储接口：任何后端实现这两个方法即可替换（文件 / Redis / 数据库）。"""

    def append(self, session_id: str, msg: Msg) -> None: ...

    def load(self, session_id: str) -> list[Msg]: ...


class JsonlSessionStore:
    """文件式实现：一个会话一个 <session_id>.jsonl，一行一条记录，只追加不改写。"""

    def __init__(self, root: str | Path = DEFAULT_SESSION_DIR) -> None:
        self.root = Path(root)

    def path(self, session_id: str) -> Path:
        return self.root / f"{session_id}.jsonl"

    def append(self, session_id: str, msg: Msg) -> None:
        path = self.path(session_id)
        path.parent.mkdir(parents=True, exist_ok=True)
        record = {"type": "msg", "ts": _generate_timestamp(), "msg": msg.to_dict()}
        with path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

    def load(self, session_id: str) -> list[Msg]:
        """按写入顺序读出全部消息；文件不存在返回空列表。"""
        path = self.path(session_id)
        if not path.exists():
            return []
        msgs: list[Msg] = []
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError:
                continue  # 进程崩溃时最后一行可能只写了一半：跳过它，保住前面的全部
            if record.get("type") == "msg":
                msgs.append(Msg.from_dict(record["msg"]))
        return msgs
