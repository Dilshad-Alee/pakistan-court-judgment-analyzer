import json
import re
from typing import Any, Optional
from app.core.logging import get_logger

logger = get_logger(__name__)


class JSONRepairService:
    """
    Attempts to parse and repair LLM JSON responses.
    Strategy:
    1. Direct parse
    2. Strip markdown fences
    3. Extract JSON object via regex
    4. Remove trailing commas
    5. Raise if all fail
    """

    def parse_and_repair(self, raw: str) -> dict[str, Any]:
        # Attempt 1: Direct
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            pass

        # Attempt 2: Strip markdown fences
        stripped = self._strip_markdown(raw)
        try:
            result = json.loads(stripped)
            logger.info("JSON repaired: stripped markdown fences")
            return result
        except json.JSONDecodeError:
            pass

        # Attempt 3: Extract JSON object
        extracted = self._extract_json_object(stripped)
        if extracted:
            try:
                result = json.loads(extracted)
                logger.info("JSON repaired: extracted JSON object")
                return result
            except json.JSONDecodeError:
                pass

        # Attempt 4: Remove trailing commas
        cleaned = self._remove_trailing_commas(extracted or stripped)
        try:
            result = json.loads(cleaned)
            logger.info("JSON repaired: removed trailing commas")
            return result
        except json.JSONDecodeError:
            pass

        logger.error(f"JSON repair failed. Raw response preview: {raw[:200]}")
        raise ValueError(f"Unable to parse LLM response as valid JSON. Preview: {raw[:200]}")

    def _strip_markdown(self, text: str) -> str:
        text = re.sub(r"^```(?:json)?\s*", "", text.strip(), flags=re.MULTILINE)
        text = re.sub(r"```\s*$", "", text.strip(), flags=re.MULTILINE)
        return text.strip()

    def _extract_json_object(self, text: str) -> Optional[str]:
        """Find first {...} block in text."""
        start = text.find("{")
        if start == -1:
            return None

        depth = 0
        for i, ch in enumerate(text[start:], start):
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    return text[start : i + 1]
        return None

    def _remove_trailing_commas(self, text: str) -> str:
        text = re.sub(r",\s*}", "}", text)
        text = re.sub(r",\s*]", "]", text)
        return text