"""插件机制：把一个外部 .py 插件加载成 Plugin（名字 + 工具 + 追加给模型的说明）。

插件文件的约定：顶层定义一个无参函数 build_plugin()，返回 Plugin。
"""

from __future__ import annotations

import importlib.util
import sys
from dataclasses import dataclass, field
from pathlib import Path

from .tool import ToolBase


@dataclass
class Plugin:
    """插件交给核心的三样东西。"""

    name: str
    tools: list[ToolBase] = field(default_factory=list)
    system_prompt: str = ""


def _resolve_plugin_path(spec: str) -> Path:
    """把 --plugin 的值变成真实文件：先当路径看，再找 ./plugins/<spec>.py（或 <spec>/__init__.py）。"""
    path = Path(spec)
    if path.is_file():
        return path
    if path.is_dir():
        init = path / "__init__.py"
        if init.is_file():
            return init
        raise FileNotFoundError(f"插件目录里没有 __init__.py: {path}")
    candidate = Path("plugins") / f"{spec}.py"
    if candidate.is_file():
        return candidate
    candidate_init = Path("plugins") / spec / "__init__.py"
    if candidate_init.is_file():
        return candidate_init
    raise FileNotFoundError(
        f"找不到插件 {spec!r}：既不是文件/目录，也不在 ./plugins/<名称>.py 里"
    )


def load_plugin(spec: str) -> Plugin:
    """加载一个插件：按文件路径 import 它，调用 build_plugin() 拿回 Plugin。"""
    path = _resolve_plugin_path(spec).resolve()
    is_package = path.name == "__init__.py"
    module_name = f"yoyo_plugin_{path.parent.name if is_package else path.stem}"
    import_spec = importlib.util.spec_from_file_location(
        module_name,
        path,
        submodule_search_locations=[str(path.parent)] if is_package else None,
    )
    if import_spec is None or import_spec.loader is None:
        raise ImportError(f"无法加载插件: {path}")
    module = importlib.util.module_from_spec(import_spec)
    sys.modules[module_name] = module  # 注册一下：插件里的 dataclass / 相对 import 才能工作
    import_spec.loader.exec_module(module)

    build = getattr(module, "build_plugin", None)
    if not callable(build):
        raise AttributeError(f"插件 {path} 里没有 build_plugin() 函数")
    plugin = build()
    if not isinstance(plugin, Plugin):
        raise TypeError(
            f"插件 {path} 的 build_plugin() 必须返回 Plugin，收到 {type(plugin).__name__}"
        )
    return plugin
