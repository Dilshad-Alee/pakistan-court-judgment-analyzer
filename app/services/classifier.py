import re
from app.core.logging import get_logger

logger = get_logger(__name__)

PAKISTANI_COURTS = [
    "Supreme Court of Pakistan",
    "Lahore High Court",
    "Sindh High Court",
    "High Court of Sindh",
    "Islamabad High Court",
    "Peshawar High Court",
    "Balochistan High Court",
    "Federal Shariat Court",
    "Supreme Appellate Court",
    "District Court",
    "Sessions Court",
    "Service Tribunal",
]

JUDGMENT_KEYWORDS = [
    r"\bpetitioner\b",
    r"\brespondent\b",
    r"\bappellant\b",
    r"\bappellee\b",
    r"\bjudgment\b",
    r"\border\b",
    r"\bdecree\b",
    r"\bherein\b",
    r"\bwrit petition\b",
    r"\bcivil appeal\b",
    r"\bcriminal appeal\b",
    r"\bcriminal petition\b",
    r"\bconstitution petition\b",
    r"\bthe court\b",
    r"\bhonourable\b",
    r"\bhonorable\b",
    r"\bheld\b",
    r"\bdismissed\b",
    r"\ballowed\b",
    r"\bdisposed of\b",
    r"\bpld\b",
    r"\bscmr\b",
    r"\bylr\b",
    r"\bmld\b",
]


class DocumentClassifier:
    """
    Rule-based pre-validator to determine if the document
    looks like a Pakistani court judgment before sending to LLM.
    """

    def rule_based_check(self, text: str) -> tuple[bool, float]:
        if not text:
            return False, 0.0

        text_lower = text.lower()
        score = 0.0

        # Check for known court names
        court_found = any(court.lower() in text_lower for court in PAKISTANI_COURTS)
        if court_found:
            score += 0.4
            logger.info("Rule-based: Pakistani court name found")

        # Check for judgment keywords
        keyword_hits = sum(
            1 for pattern in JUDGMENT_KEYWORDS if re.search(pattern, text_lower)
        )
        keyword_ratio = keyword_hits / len(JUDGMENT_KEYWORDS)
        score += keyword_ratio * 0.6

        logger.info(
            f"Rule-based validation: court_found={court_found}, "
            f"keyword_hits={keyword_hits}/{len(JUDGMENT_KEYWORDS)}, score={score:.2f}"
        )

        is_valid = score >= 0.25
        return is_valid, round(score, 2)