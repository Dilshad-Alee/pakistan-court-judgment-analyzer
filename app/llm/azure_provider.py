import base64
import httpx
from app.llm.base import BaseLLMProvider
from app.config.settings import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()


class AzureOpenAIProvider(BaseLLMProvider):
    """Azure OpenAI GPT-5 provider with text and multimodal support."""

    def __init__(self):
        self.api_key = settings.AZURE_OPENAI_API_KEY
        self.endpoint = settings.AZURE_OPENAI_ENDPOINT
        self.deployment = settings.AZURE_OPENAI_DEPLOYMENT_NAME
        self.api_version = settings.AZURE_OPENAI_API_VERSION
        self.timeout = settings.LLM_TIMEOUT

    @property
    def provider_name(self) -> str:
        return "azure_openai"

    def _build_url(self) -> str:
        return (
            f"{self.endpoint}/openai/deployments/{self.deployment}"
            f"/chat/completions?api-version={self.api_version}"
        )

    def _headers(self) -> dict:
        return {
            "api-key": self.api_key,
            "Content-Type": "application/json",
        }

    async def complete_text(
        self,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int = 8000,
    ) -> str:
        payload = {
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            # GPT-5 uses max_completion_tokens (not max_tokens)
            # temperature is intentionally omitted — GPT-5 rejects any value other than default
            "max_completion_tokens": max_tokens,
        }

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                self._build_url(),
                headers=self._headers(),
                json=payload,
            )
            response.raise_for_status()
            data = response.json()
            return data["choices"][0]["message"]["content"]

    async def complete_multimodal(
        self,
        system_prompt: str,
        user_prompt: str,
        pdf_bytes: bytes,
        max_tokens: int = 8000,
    ) -> str:
        """
        Send scanned PDF pages as base64 images to GPT-5 multimodal.
        Converts each PDF page to an image for LLM vision processing.
        """
        import fitz

        logger.info("Azure multimodal: converting PDF pages to images")
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        image_messages = []

        for page_num, page in enumerate(doc):
            mat = fitz.Matrix(2.0, 2.0)  # 2x scale for clarity
            pix = page.get_pixmap(matrix=mat)
            img_bytes = pix.tobytes("png")
            b64 = base64.b64encode(img_bytes).decode("utf-8")

            image_messages.append({
                "type": "image_url",
                "image_url": {
                    "url": f"data:image/png;base64,{b64}",
                    "detail": "high",
                },
            })

            logger.debug(f"Azure multimodal: encoded page {page_num + 1}/{len(doc)}")

        doc.close()

        content = image_messages + [{"type": "text", "text": user_prompt}]

        payload = {
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": content},
            ],
            # GPT-5 uses max_completion_tokens (not max_tokens)
            # temperature is intentionally omitted — GPT-5 rejects any value other than default
            "max_completion_tokens": max_tokens,
        }

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                self._build_url(),
                headers=self._headers(),
                json=payload,
            )
            response.raise_for_status()
            data = response.json()
            return data["choices"][0]["message"]["content"]