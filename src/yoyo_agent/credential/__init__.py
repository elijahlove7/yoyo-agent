"""凭据模块：各家 API 的密钥与地址。"""

from ._base import CredentialBase
from ._deepseek import DeepSeekCredential

__all__ = ["CredentialBase", "DeepSeekCredential"]
