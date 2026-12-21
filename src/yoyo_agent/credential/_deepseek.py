"""DeepSeek凭据"""

from __future__ import annotations

from dataclasses import dataclass

from ._base import CredentialBase

_DEEPSEEK_BASE_URL = "https://api.deepseek.com"

@dataclass(kw_only = True)
class DeepSeekCredential(CredentialBase):
    """DeepSeek的API凭据"""
    
    type: str = "deepseek_credential"
    api_key: str
    base_url: str = _DEEPSEEK_BASE_URL