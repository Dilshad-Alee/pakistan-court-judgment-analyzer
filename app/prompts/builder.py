from app.core.logging import get_logger

logger = get_logger(__name__)

SYSTEM_PROMPT = """You are a specialist Pakistani legal document analyzer.
Your sole task is to extract structured information from Pakistani court judgments.
You MUST return ONLY a valid JSON object. No markdown. No explanation. No preamble.
Never hallucinate. If a field cannot be found, use null or an empty array as appropriate.
All confidence_scores must be floats between 0.0 and 1.0."""

VALIDATION_SYSTEM_PROMPT = """You are a Pakistani legal document classifier.
Return ONLY a JSON object with two fields: "is_judgment" (boolean) and "confidence" (float 0-1).
No explanation. No markdown."""

OUTPUT_SCHEMA = """{
  "court_name": "string",
  "case_number": ["string"],
  "case_type": ["string"],
  "bench_size": null_or_integer,
  "judges_names": ["string"],
  "author_judge": null_or_string,
  "parties": {
    "petitioner": ["string"],
    "respondent": ["string"]
  },
  "advocates": {
    "petitioner_advocates": ["string"],
    "respondent_advocates": ["string"]
  },
  "jurisdiction_classification": null_or_string,
  "constitutional_articles": ["string"],
  "statutes_rules": ["string"],
  "evidences": ["string"],
  "court_observations": ["string"],
  "ratio_decidendi": ["string"],
  "obiter_dicta": ["string"],
  "references": ["string"],
  "final_decision": null_or_string,
  "confidence_scores": {
    "court_name": 0.0,
    "case_number": 0.0,
    "case_type": 0.0,
    "bench_size": 0.0,
    "judges_names": 0.0,
    "author_judge": 0.0,
    "parties": 0.0,
    "advocates": 0.0,
    "jurisdiction_classification": 0.0,
    "constitutional_articles": 0.0,
    "statutes_rules": 0.0,
    "evidences": 0.0,
    "court_observations": 0.0,
    "ratio_decidendi": 0.0,
    "obiter_dicta": 0.0,
    "references": 0.0,
    "final_decision": 0.0,
    "overall": 0.0
  }
}"""


class PromptBuilder:

    def build_extraction_prompt(self, text: str) -> str:
        return f"""Extract all legal information from the following Pakistani court judgment.

REQUIRED OUTPUT SCHEMA:
{OUTPUT_SCHEMA}

EXTRACTION RULES:
- court_name: Full official court name
- case_number: All case/petition/appeal numbers found
- case_type: e.g. Writ Petition, Civil Appeal, Criminal Appeal, Constitution Petition
- bench_size: Integer count of judges on bench
- judges_names: Full names of all judges
- author_judge: Judge who authored the judgment (if mentioned)
- parties.petitioner: All petitioner/appellant names
- parties.respondent: All respondent/appellee names
- advocates.petitioner_advocates: All advocates appearing for petitioners
- advocates.respondent_advocates: All advocates appearing for respondents
- jurisdiction_classification: Original / Appellate / Revisional / Constitutional
- constitutional_articles: All constitutional articles/provisions cited (e.g. "Article 199")
- statutes_rules: All Acts, Ordinances, Rules, SROs cited
- evidences: Key pieces of evidence mentioned
- court_observations: Significant observations made by the court
- ratio_decidendi: The binding legal reasoning/principle
- obiter_dicta: Non-binding observations
- references: All cited cases with citations (e.g. "PLD 2020 SC 1, SCMR 2021 345, PLJ 2022 SC 123")
- final_decision: Summary of final order/decision(e.g allowed, dismissed, rejected, accepted, partially allowed,remanded, etc)
- confidence_scores: Per-field confidence 0.0–1.0, overall average

JUDGMENT TEXT:
{text[:15000]}"""

    def build_multimodal_extraction_prompt(self) -> str:
        return f"""You are analyzing scanned pages of a Pakistani court judgment.
Extract all legal information visible in these pages.

REQUIRED OUTPUT SCHEMA:
{OUTPUT_SCHEMA}

Apply the same extraction rules as for text-based judgments.
Return ONLY the JSON object. No markdown. No explanation."""

    def build_validation_prompt(self, text: str) -> str:
        return f"""Determine if the following document is a Pakistani court judgment.

Return ONLY:
{{"is_judgment": true_or_false, "confidence": 0.0_to_1.0}}

DOCUMENT EXCERPT:
{text[:40000]}"""