"""消息内容的构建块（content blocks）"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class TextBlock:
    """一段文本"""
    
    text: str

@dataclass
class ToolCallBlock:
    """模型请求调用某个工具"""
    
    id: str
    name: str
    input: str

@dataclass
class ToolResultBlock:
    """工具执行的结果，准备回灌给模型"""

    id: str
    name: str
    output: str = ""
    is_error: bool = False


ContentBlock = TextBlock | ToolCallBlock | ToolResultBlock
    