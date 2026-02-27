"""
Upload route – POST /api/upload
Accepts a PDF file upload, extracts and returns its text content.
"""

import logging

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.models.schemas import UploadResponse
from app.services.pdf_parser import PDFParser

logger = logging.getLogger(__name__)
router = APIRouter()

# Max accepted CV file size: 10 MB
MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024


@router.post("/upload", response_model=UploadResponse)
async def upload_cv(file: UploadFile = File(...)) -> UploadResponse:
    """
    Parse an uploaded PDF CV and return extracted text.

    The frontend stores the returned `cv_text` and sends it along with
    subsequent chat messages so the LLM can personalise its responses.
    """
    # Validate file type
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=415,
            detail="Only PDF files are accepted. Please upload a .pdf file.",
        )

    # Read file bytes
    pdf_bytes = await file.read()

    # Enforce size limit
    if len(pdf_bytes) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(
            status_code=413,
            detail="File is too large. Maximum allowed size is 10 MB.",
        )

    # Parse text from PDF
    parser = PDFParser()
    try:
        cv_text, page_count = parser.parse(pdf_bytes, filename=file.filename)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    logger.info("CV uploaded: '%s' (%d pages)", file.filename, page_count)

    return UploadResponse(
        filename=file.filename,
        cv_text=cv_text,
        page_count=page_count,
    )
