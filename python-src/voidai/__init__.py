"""VOIDAI - GPT chat with the PHB human-agent basis."""

__version__ = "0.7.11"

from .bot import VoidBot
from .sdk import ChatResult, ImageResult, VoidAIClient, VoidAIError

__all__ = ["ChatResult", "ImageResult", "VoidAIClient", "VoidAIError", "VoidBot", "__version__"]
