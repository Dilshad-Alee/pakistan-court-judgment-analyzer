from enum import Enum


class DocumentType(str, Enum):
    DIGITAL_PDF = "digital_pdf"
    SCANNED_PDF = "scanned_pdf"
    DOCX = "docx"
    TXT = "txt"
    RAW_TEXT = "raw_text"


class LLMProvider(str, Enum):
    AZURE = "azure"
    GEMINI = "gemini"