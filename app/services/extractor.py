import io
from pathlib import Path
from typing import Optional
from app.models.request import DocumentType
from app.core.logging import get_logger, TimingLogger
from app.config.settings import get_settings

logger = get_logger(__name__)
settings = get_settings()


class FileExtractor:
    """
    Responsible for detecting document type and extracting text.
    For scanned PDFs, returns None text — signals LLM pipeline to use multimodal.
    """

    def detect_document_type(
        self,
        filename: Optional[str],
        content: bytes,
        raw_text: Optional[str] = None,
    ) -> DocumentType:
        # Only treat as raw text if EXPLICITLY provided AND no file content
        if raw_text and raw_text.strip() and not content:
            logger.info("Document type detected: RAW_TEXT")
            return DocumentType.RAW_TEXT

        ext = Path(filename).suffix.lower() if filename else ""

        if ext == ".txt":
            logger.info("Document type detected: TXT")
            return DocumentType.TXT

        if ext == ".docx":
            logger.info("Document type detected: DOCX")
            return DocumentType.DOCX

        if ext == ".pdf" or content[:4] == b"%PDF":
            doc_type = self._classify_pdf(content)
            logger.info(f"Document type detected: {doc_type}")
            return doc_type

        # Fallback: try as text
        logger.warning("Unknown extension, falling back to TXT")
        return DocumentType.TXT

    def _classify_pdf(self, content: bytes) -> DocumentType:
        """Classify PDF as digital or scanned based on extractable text."""
        try:
            import fitz  # PyMuPDF

            doc = fitz.open(stream=content, filetype="pdf")
            total_chars = 0
            total_pages = len(doc)

            for page in doc:
                text = page.get_text("text")
                total_chars += len(text.strip())

            doc.close()

            if total_pages == 0:
                return DocumentType.SCANNED_PDF

            avg_chars_per_page = total_chars / total_pages
            threshold = settings.SCANNED_PDF_TEXT_THRESHOLD

            if avg_chars_per_page < threshold:
                logger.info(
                    f"PDF classified as SCANNED: avg_chars_per_page={avg_chars_per_page:.1f} < threshold={threshold}"
                )
                return DocumentType.SCANNED_PDF

            logger.info(
                f"PDF classified as DIGITAL: avg_chars_per_page={avg_chars_per_page:.1f}"
            )
            return DocumentType.DIGITAL_PDF

        except Exception as e:
            logger.error(f"PDF classification error: {e}, defaulting to SCANNED_PDF")
            return DocumentType.SCANNED_PDF

    def extract_text(
        self,
        doc_type: DocumentType,
        content: bytes,
        filename: Optional[str] = None,
        raw_text: Optional[str] = None,
    ) -> Optional[str]:
        """
        Extract text from document.
        Returns None for SCANNED_PDF (LLM handles it natively).
        """
        with TimingLogger(logger, f"text_extraction_{doc_type}"):
            if doc_type == DocumentType.RAW_TEXT:
                return raw_text

            if doc_type == DocumentType.TXT:
                return self._extract_txt(content)

            if doc_type == DocumentType.DOCX:
                return self._extract_docx(content)

            if doc_type == DocumentType.DIGITAL_PDF:
                return self._extract_digital_pdf(content)

            if doc_type == DocumentType.SCANNED_PDF:
                logger.info("Scanned PDF detected — skipping text extraction, using multimodal LLM")
                return None

        return None

    def _extract_txt(self, content: bytes) -> str:
        for encoding in ["utf-8", "latin-1", "cp1252"]:
            try:
                return content.decode(encoding)
            except UnicodeDecodeError:
                continue
        return content.decode("utf-8", errors="replace")

    def _extract_docx(self, content: bytes) -> str:
        try:
            import docx

            doc = docx.Document(io.BytesIO(content))
            paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
            return "\n".join(paragraphs)
        except Exception as e:
            logger.error(f"DOCX extraction error: {e}")
            raise ValueError(f"Failed to extract DOCX content: {e}")

    def _extract_digital_pdf(self, content: bytes) -> str:
        try:
            import fitz

            doc = fitz.open(stream=content, filetype="pdf")
            pages_text = []
            for page in doc:
                text = page.get_text("text")
                if text.strip():
                    pages_text.append(text)
            doc.close()
            return "\n\n".join(pages_text)
        except Exception as e:
            logger.error(f"Digital PDF extraction error: {e}")
            raise ValueError(f"Failed to extract PDF content: {e}")