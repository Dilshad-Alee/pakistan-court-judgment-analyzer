import base64
import httpx
from app.llm.base import BaseLLMProvider
from app.config.settings import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()


class GeminiProvider(BaseLLMProvider):
    """Google Gemini 2.5 Flash provider — fallback for Azure failures."""

    BASE_URL = "https://generativelanguage.googleapis.com/v1beta/models"

    def __init__(self):
        self.api_key = settings.GEMINI_API_KEY
        self.model = settings.GEMINI_MODEL
        self.timeout = settings.LLM_TIMEOUT

    @property
    def provider_name(self) -> str:
        return "gemini"

    def _build_url(self, endpoint: str) -> str:
        return f"{self.BASE_URL}/{self.model}:{endpoint}?key={self.api_key}"

    async def complete_text(
        self,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int = 8000,
    ) -> str:
        payload = {
            "system_instruction": {
                "parts": [{"text": system_prompt}]
            },
            "contents": [
                {
                    "role": "user",
                    "parts": [{"text": user_prompt}],
                }
            ],
            "generationConfig": {
                "maxOutputTokens": max_tokens,
                "temperature": 0.0,
            },
        }

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                self._build_url("generateContent"),
                json=payload,
            )
            response.raise_for_status()
            data = response.json()
            return data["candidates"][0]["content"]["parts"][0]["text"]

    async def complete_multimodal(
        self,
        system_prompt: str,
        user_prompt: str,
        pdf_bytes: bytes,
        max_tokens: int = 8000,
    ) -> str:
        """Send scanned PDF natively to Gemini (supports PDF as inline data)."""
        logger.info("Gemini multimodal: sending PDF as inline data")
        b64_pdf = base64.b64encode(pdf_bytes).decode("utf-8")

        payload = {
            "system_instruction": {
                "parts": [{"text": system_prompt}]
            },
            "contents": [
                {
                    "role": "user",
                    "parts": [
                        {
                            "inline_data": {
                                "mime_type": "application/pdf",
                                "data": b64_pdf,
                            }
                        },
                        {"text": user_prompt},
                    ],
                }
            ],
            "generationConfig": {
                "maxOutputTokens": max_tokens,
                "temperature": 0.0,
            },
        }

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                self._build_url("generateContent"),
                json=payload,
            )
            response.raise_for_status()
            data = response.json()
            return data["candidates"][0]["content"]["parts"][0]["text"]