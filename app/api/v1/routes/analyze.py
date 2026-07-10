import uuid
from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Depends
from typing import Optional
from app.services.analyzer import JudgmentAnalyzerService
from app.models.response import (
    JudgmentAnalysisResponse,
    InvalidDocumentResponse,
    ErrorResponse,
)
from app.config.settings import Settings, get_settings
from app.core.logging import get_logger, request_id_var

logger = get_logger(__name__)
router = APIRouter()


def get_analyzer() -> JudgmentAnalyzerService:
    return JudgmentAnalyzerService()


@router.post(
    "/analyze",
    response_model=None,
    summary="Analyze Pakistani Court Judgment",
    description=(
        "Upload a court judgment (PDF, DOCX, TXT) or provide raw text. "
        "The backend automatically determines document type and processing strategy."
    ),
    responses={
        200: {"description": "Successful analysis or invalid document response"},
        400: {"model": ErrorResponse, "description": "Bad request"},
        413: {"model": ErrorResponse, "description": "File too large"},
        500: {"model": ErrorResponse, "description": "Internal server error"},
    },
)
async def analyze_judgment(
    file: Optional[UploadFile] = File(None, description="PDF, DOCX, or TXT file"),
    raw_text: Optional[str] = Form(None, description="Raw judgment text"),
    settings: Settings = Depends(get_settings),
    analyzer: JudgmentAnalyzerService = Depends(get_analyzer),
):
    # Set request ID for log correlation
    req_id = str(uuid.uuid4())
    request_id_var.set(req_id)
    logger.info(f"Incoming request: request_id={req_id}")

    # Validate input — need at least a file or non-empty raw_text
    has_file = file is not None
    has_raw_text = raw_text and raw_text.strip()

    if not has_file and not has_raw_text:
        raise HTTPException(
            status_code=400,
            detail="Either a file or raw_text must be provided.",
        )

    content = b""
    filename = None

    if has_file:
        # Validate file extension
        if file.filename:
            ext = file.filename.rsplit(".", 1)[-1].lower()
            if ext not in settings.ALLOWED_EXTENSIONS:
                raise HTTPException(
                    status_code=400,
                    detail=f"Unsupported file type: .{ext}. Allowed: {settings.ALLOWED_EXTENSIONS}",
                )

        content = await file.read()

        # Validate file size
        max_bytes = settings.MAX_FILE_SIZE_MB * 1024 * 1024
        if len(content) > max_bytes:
            raise HTTPException(
                status_code=413,
                detail=f"File exceeds maximum size of {settings.MAX_FILE_SIZE_MB}MB.",
            )

        filename = file.filename
        logger.info(f"File received: filename={filename}, size={len(content)} bytes")

    try:
        result = await analyzer.analyze(
            content=content,
            filename=filename,
            # Never pass raw_text when a file is uploaded — avoids misclassification
            raw_text=raw_text if not has_file else None,
        )
        return result

    except Exception as e:
        logger.error(f"Unhandled error during analysis: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")