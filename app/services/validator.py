from app.services.classifier import DocumentClassifier
from app.core.logging import get_logger, TimingLogger

logger = get_logger(__name__)
classifier = DocumentClassifier()


class JudgmentValidator:
    """
    Hybrid validator: rule-based fast check + LLM semantic check.
    For scanned PDFs, skip rule-based (no text) and rely on LLM response.
    """

    def validate_text_based(self, text: str) -> tuple[bool, float]:
        """Run rule-based validation on extracted text."""
        with TimingLogger(logger, "rule_based_validation"):
            is_valid, score = classifier.rule_based_check(text)
            logger.info(
                f"Rule-based validation completed: is_valid={is_valid}, score={score}"
            )
            return is_valid, score

    def is_low_confidence(self, score: float) -> bool:
        return score < 0.25