import time
from typing import Optional
from app.models.request import DocumentType
from app.models.response import (
    JudgmentAnalysisResponse,
    InvalidDocumentResponse,
    Parties,
    Advocates,
    ConfidenceScores,
)
from app.services.extractor import FileExtractor
from app.services.validator import JudgmentValidator
from app.llm.orchestrator import LLMOrchestrator
from app.prompts.builder import PromptBuilder, SYSTEM_PROMPT, VALIDATION_SYSTEM_PROMPT
from app.utils.json_repair import JSONRepairService
from app.core.logging import get_logger, TimingLogger

logger = get_logger(__name__)


class JudgmentAnalyzerService:
    """
    Main orchestration service.
    Coordinates: extraction → validation → LLM → parsing → response.
    """

    def __init__(self):
        self.extractor = FileExtractor()
        self.validator = JudgmentValidator()
        self.orchestrator = LLMOrchestrator()
        self.prompt_builder = PromptBuilder()
        self.json_repair = JSONRepairService()

    async def analyze(
        self,
        content: bytes,
        filename: Optional[str],
        raw_text: Optional[str] = None,
    ) -> JudgmentAnalysisResponse | InvalidDocumentResponse:
        start_time = time.perf_counter()
        logger.info(f"Document uploaded: filename={filename}, size={len(content)} bytes")

        # Step 1: Detect document type
        doc_type = self.extractor.detect_document_type(filename, content, raw_text)
        logger.info(f"Document classified: {doc_type}")

        # Step 2: Extract text (None for scanned PDF)
        text = self.extractor.extract_text(doc_type, content, filename, raw_text)

        # Step 3: Validate (rule-based if text available)
        is_valid = await self._validate_document(doc_type, text, content)
        if not is_valid:
            logger.warning("Judgment validation failed: not a Pakistani court judgment")
            return InvalidDocumentResponse()

        logger.info("Judgment validation completed: document accepted")

        # Step 4: Run LLM extraction
        raw_json, provider = await self._run_llm_extraction(doc_type, text, content)
        logger.info(f"LLM extraction completed via provider={provider}")

        # Step 5: Parse and validate JSON
        with TimingLogger(logger, "json_parsing"):
            parsed = self.json_repair.parse_and_repair(raw_json)

        # Step 6: Map to typed response
        result = self._map_to_response(parsed)

        elapsed_ms = (time.perf_counter() - start_time) * 1000
        logger.info(f"Request completed: processing_time_ms={elapsed_ms:.2f}")
        return result

    async def _validate_document(
        self,
        doc_type: DocumentType,
        text: Optional[str],
        content: bytes,
    ) -> bool:
        # For scanned PDFs: skip rule-based, rely on LLM validation
        if doc_type == DocumentType.SCANNED_PDF:
            logger.info("Scanned PDF: skipping rule-based validation, trusting multimodal LLM")
            return True

        if not text:
            return False

        # Rule-based check first (fast)
        is_valid, score = self.validator.validate_text_based(text)

        if is_valid:
            return True

        # If rule-based is uncertain, use LLM for semantic validation
        if score > 0.10:
            logger.info(f"Rule-based borderline (score={score}), running LLM validation")
            return await self._llm_validation(text)

        return False

    async def _llm_validation(self, text: str) -> bool:
        try:
            prompt = self.prompt_builder.build_validation_prompt(text)
            raw, _ = await self.orchestrator.complete_text(
                VALIDATION_SYSTEM_PROMPT, prompt, max_tokens=200
            )
            parsed = self.json_repair.parse_and_repair(raw)
            is_judgment = parsed.get("is_judgment", False)
            confidence = parsed.get("confidence", 0.0)
            logger.info(f"LLM validation: is_judgment={is_judgment}, confidence={confidence}")
            return bool(is_judgment) and float(confidence) >= 0.5
        except Exception as e:
            logger.error(f"LLM validation error: {e}")
            return False

    async def _run_llm_extraction(
        self,
        doc_type: DocumentType,
        text: Optional[str],
        content: bytes,
    ) -> tuple[str, str]:
        if doc_type == DocumentType.SCANNED_PDF:
            logger.info("Using multimodal LLM pipeline for scanned PDF")
            prompt = self.prompt_builder.build_multimodal_extraction_prompt()
            with TimingLogger(logger, "multimodal_llm_extraction"):
                return await self.orchestrator.complete_multimodal(
                    SYSTEM_PROMPT, prompt, content
                )
        else:
            logger.info("Using text LLM pipeline")
            prompt = self.prompt_builder.build_extraction_prompt(text or "")
            with TimingLogger(logger, "text_llm_extraction"):
                return await self.orchestrator.complete_text(SYSTEM_PROMPT, prompt)

    def _map_to_response(self, data: dict) -> JudgmentAnalysisResponse:
        """Safely map raw dict to typed Pydantic response. Never crashes."""
        try:
            parties_raw = data.get("parties", {})
            advocates_raw = data.get("advocates", {})
            scores_raw = data.get("confidence_scores", {})

            parties = Parties(
                petitioner=self._safe_list(parties_raw.get("petitioner")),
                respondent=self._safe_list(parties_raw.get("respondent")),
            )
            advocates = Advocates(
                petitioner_advocates=self._safe_list(
                    advocates_raw.get("petitioner_advocates")
                ),
                respondent_advocates=self._safe_list(
                    advocates_raw.get("respondent_advocates")
                ),
            )
            confidence = ConfidenceScores(
                court_name=self._safe_float(scores_raw.get("court_name")),
                case_number=self._safe_float(scores_raw.get("case_number")),
                case_type=self._safe_float(scores_raw.get("case_type")),
                bench_size=self._safe_float(scores_raw.get("bench_size")),
                judges_names=self._safe_float(scores_raw.get("judges_names")),
                author_judge=self._safe_float(scores_raw.get("author_judge")),
                parties=self._safe_float(scores_raw.get("parties")),
                advocates=self._safe_float(scores_raw.get("advocates")),
                jurisdiction_classification=self._safe_float(
                    scores_raw.get("jurisdiction_classification")
                ),
                constitutional_articles=self._safe_float(
                    scores_raw.get("constitutional_articles")
                ),
                statutes_rules=self._safe_float(scores_raw.get("statutes_rules")),
                evidences=self._safe_float(scores_raw.get("evidences")),
                court_observations=self._safe_float(scores_raw.get("court_observations")),
                ratio_decidendi=self._safe_float(scores_raw.get("ratio_decidendi")),
                obiter_dicta=self._safe_float(scores_raw.get("obiter_dicta")),
                references=self._safe_float(scores_raw.get("references")),
                final_decision=self._safe_float(scores_raw.get("final_decision")),
                overall=self._safe_float(scores_raw.get("overall")),
            )

            return JudgmentAnalysisResponse(
                court_name=str(data.get("court_name") or ""),
                case_number=self._safe_list(data.get("case_number")),
                case_type=self._safe_list(data.get("case_type")),
                bench_size=self._safe_int(data.get("bench_size")),
                judges_names=self._safe_list(data.get("judges_names")),
                author_judge=self._safe_str(data.get("author_judge")),
                parties=parties,
                advocates=advocates,
                jurisdiction_classification=self._safe_str(
                    data.get("jurisdiction_classification")
                ),
                constitutional_articles=self._safe_list(
                    data.get("constitutional_articles")
                ),
                statutes_rules=self._safe_list(data.get("statutes_rules")),
                evidences=self._safe_list(data.get("evidences")),
                court_observations=self._safe_list(data.get("court_observations")),
                ratio_decidendi=self._safe_list(data.get("ratio_decidendi")),
                obiter_dicta=self._safe_list(data.get("obiter_dicta")),
                references=self._safe_list(data.get("references")),
                final_decision=self._safe_str(data.get("final_decision")),
                confidence_scores=confidence,
            )
        except Exception as e:
            logger.error(f"Response mapping error: {e}")
            return JudgmentAnalysisResponse()

    def _safe_list(self, val) -> list[str]:
        if isinstance(val, list):
            return [str(i) for i in val if i]
        if isinstance(val, str) and val.strip():
            return [val]
        return []

    def _safe_str(self, val) -> Optional[str]:
        if val is None or val == "" or val == "null":
            return None
        return str(val)

    def _safe_int(self, val) -> Optional[int]:
        try:
            return int(val) if val is not None else None
        except (ValueError, TypeError):
            return None

    def _safe_float(self, val) -> float:
        try:
            return float(val) if val is not None else 0.0
        except (ValueError, TypeError):
            return 0.0