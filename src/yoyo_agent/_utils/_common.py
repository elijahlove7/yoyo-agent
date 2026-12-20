"""通用小工具"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

def _generate_id() -> str:
    """生成一个随机 id（32位十六进制字符串）"""
    return uuid.uuid4().hex

def _generate_timestamp() -> str:
    """生成当前时间的 ISO 8601 字符串"""
    return datetime.now(timezone.utc).isoformat()