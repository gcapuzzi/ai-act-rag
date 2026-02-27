"""
PDFParser – extracts plain text from an uploaded PDF file using pdfminer.six.
Pure-Python implementation: no C compiler required.
"""

import io
import logging
from typing import Tuple

from pdfminer.high_level import extract_text_to_fp
from pdfminer.layout import LAParams
from pdfminer.pdfpage import PDFPage

logger = logging.getLogger(__name__)


class PDFParser:
    """Extracts plain text from a PDF byte stream using pdfminer.six."""

    def parse(self, pdf_bytes: bytes, filename: str = "document.pdf") -> Tuple[str, int]:
        """
        Extract text from a PDF byte buffer.

        Args:
            pdf_bytes: Raw bytes of the uploaded PDF file.
            filename:  Original filename (used for logging only).

        Returns:
            A tuple of (extracted_text, page_count).

        Raises:
            ValueError: If the PDF cannot be read or yields no text.
        """
        try:
            pdf_stream = io.BytesIO(pdf_bytes)

            # Count pages
            page_count = sum(
                1 for _ in PDFPage.get_pages(io.BytesIO(pdf_bytes), check_extractable=True)
            )

            # Extract full text
            output_buffer = io.StringIO()
            extract_text_to_fp(
                pdf_stream,
                output_buffer,
                laparams=LAParams(),
                output_type="text",
                codec="utf-8",
            )
            full_text = output_buffer.getvalue().strip()

        except Exception as exc:
            raise ValueError(f"Cannot parse PDF '{filename}': {exc}") from exc

        if not full_text:
            raise ValueError(
                f"No readable text found in '{filename}'. "
                "The PDF may be scanned or image-only."
            )

        logger.info(
            "Parsed '%s': %d pages, %d characters extracted.",
            filename,
            page_count,
            len(full_text),
        )
        return full_text, page_count

