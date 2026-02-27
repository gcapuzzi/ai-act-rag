"""
Pydantic v2 request/response schemas for the AcceleratorBot API.
"""

from typing import Optional
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """Payload sent by the frontend for each chat turn."""

    session_id: str = Field(..., description="Unique session identifier (UUID)")
    message: str = Field(..., min_length=1, description="User's message text")
    cv_text: Optional[str] = Field(
        default=None,
        description="Extracted CV text (populated after PDF upload)",
    )


class ChatResponse(BaseModel):
    """Response returned by the chat endpoint."""

    reply: str = Field(..., description="Bot's reply message")
    score: Optional[int] = Field(
        default=None,
        ge=0,
        le=100,
        description="Application score 0–100 (only after scoring is triggered)",
    )
    verdict: Optional[str] = Field(
        default=None,
        description="Verdict label: 'Strong Fit', 'Possible Fit', or 'Not a Fit'",
    )
    justification: Optional[str] = Field(
        default=None,
        description="Brief written justification for the score",
    )


class UploadResponse(BaseModel):
    """Response returned by the CV upload endpoint."""

    filename: str = Field(..., description="Original filename of the uploaded PDF")
    cv_text: str = Field(..., description="Plain text extracted from the PDF")
    page_count: int = Field(..., description="Number of pages in the uploaded PDF")
