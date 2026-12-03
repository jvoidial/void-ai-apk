"""VOIDAI - GPT chat with the PHB human-agent basis."""

__version__ = "0.3.0"

from .sdk import ChatResult, VoidAIClient, VoidAIError

__all__ = ["ChatResult", "VoidAIClient", "VoidAIError", "__version__"]
