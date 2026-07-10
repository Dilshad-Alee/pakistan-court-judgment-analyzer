from abc import ABC, abstractmethod
from typing import Optional


class BaseLLMProvider(ABC):
    """Abstract base for all LLM providers."""

    @abstractmethod
    async def complete_text(
        self,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int = 8000,
    ) -> str:
        """Send text prompt, return raw string response."""
        ...

    @abstractmethod
    async def complete_multimodal(
        self,
        system_prompt: str,
        user_prompt: str,
        pdf_bytes: bytes,
        max_tokens: int = 8000,
    ) -> str:
        """Send multimodal prompt with PDF, return raw string response."""
        ...

    @property
    @abstractmethod
    def provider_name(self) -> str:
        ...