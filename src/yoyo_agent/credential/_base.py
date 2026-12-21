"""凭据基类"""

from __future__ import annotations

from dataclasses import dataclass, field

from .._utils._common import _generate_id


@dataclass(kw_only = True)
class CredentialBase:
    """所有供应商凭据的基类"""
    
    id: str = field(default_factory = _generate_id)
    name: str = ""