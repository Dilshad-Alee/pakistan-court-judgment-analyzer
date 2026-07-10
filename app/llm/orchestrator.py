from typing import Optional
from app.llm.base import BaseLLMProvider
from app.llm.azure_provider import AzureOpenAIProvider
from app.llm.gemini_provider import GeminiProvider
from app.config.settings import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()


class LLMOrchestrator:
    """
    Manages provider selection and retry logic.

    Strategy:
    1. Try Azure (up to LLM_MAX_RETRIES times)
    2. Fallback to Gemini
    3. Raise if both fail
    """

    def __init__(self):
        self._azure = AzureOpenAIProvider()
        self._gemini = GeminiProvider()

    async def complete_text(
        self,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int = 8000,
    ) -> tuple[str, str]:
        """Returns (response_text, provider_used)."""
        return await self._execute(
            method="text",
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            pdf_bytes=None,
            max_tokens=max_tokens,
        )

    async def complete_multimodal(
        self,
        system_prompt: str,
        user_prompt: str,
        pdf_bytes: bytes,
        max_tokens: int = 8000,
    ) -> tuple[str, str]:
        """Returns (response_text, provider_used)."""
        return await self._execute(
            method="multimodal",
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            pdf_bytes=pdf_bytes,
            max_tokens=max_tokens,
        )

    async def _execute(
        self,
        method: str,
        system_prompt: str,
        user_prompt: str,
        pdf_bytes: Optional[bytes],
        max_tokens: int,
    ) -> tuple[str, str]:
        max_retries = settings.LLM_MAX_RETRIES
        azure_errors = []

        # Try Azure with retries
        for attempt in range(max_retries + 1):
            try:
                logger.info(f"Azure attempt {attempt + 1}/{max_retries + 1}")
                result = await self._call_provider(
                    self._azure, method, system_prompt, user_prompt, pdf_bytes, max_tokens
                )
                logger.info("Azure completed successfully")
                return result, "azure"
            except Exception as e:
                logger.warning(f"Azure attempt {attempt + 1} failed: {e}")
                azure_errors.append(str(e))

        logger.error(f"Azure failed after {max_retries + 1} attempts: {azure_errors}")
        logger.info("Falling back to Gemini")

        # Gemini fallback
        try:
            result = await self._call_provider(
                self._gemini, method, system_prompt, user_prompt, pdf_bytes, max_tokens
            )
            logger.info("Gemini completed successfully")
            return result, "gemini"
        except Exception as e:
            logger.error(f"Gemini also failed: {e}")
            raise RuntimeError(
                f"All LLM providers failed. Azure errors: {azure_errors}. Gemini error: {e}"
            )

    async def _call_provider(
        self,
        provider: BaseLLMProvider,
        method: str,
        system_prompt: str,
        user_prompt: str,
        pdf_bytes: Optional[bytes],
        max_tokens: int,
    ) -> str:
        if method == "text":
            return await provider.complete_text(system_prompt, user_prompt, max_tokens)
        elif method == "multimodal":
            return await provider.complete_multimodal(
                system_prompt, user_prompt, pdf_bytes, max_tokens
            )
        raise ValueError(f"Unknown method: {method}")