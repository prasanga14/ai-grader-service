import base64
import fitz  # PyMuPDF
import httpx
from typing import Tuple, List, Optional
import logging

logger = logging.getLogger(__name__)


async def load_pdf_bytes(pdf_source: str) -> bytes:
    """Loads PDF bytes from either HTTP URL, base64 string, or local file path."""
    if pdf_source.startswith("http://") or pdf_source.startswith("https://"):
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.get(pdf_source)
            resp.raise_for_status()
            return resp.content
    elif pdf_source.startswith("data:application/pdf;base64,"):
        b64_data = pdf_source.split("data:application/pdf;base64,")[1]
        return base64.b64decode(b64_data)
    else:
        # Assume base64 string or local file
        try:
            return base64.b64decode(pdf_source)
        except Exception:
            with open(pdf_source, "rb") as f:
                return f.read()


async def extract_pdf_content(pdf_source: str) -> Tuple[str, List[str]]:
    """
    Extracts content from a PDF assignment submission.
    Returns a tuple: (extracted_text, list_of_page_image_base64_strings)

    - If the PDF contains native text (Word-to-PDF), extracted_text will be populated.
    - If the PDF contains handwritten scans or pictures, page images will be returned for Vision LLM.
    """
    try:
        pdf_bytes = await load_pdf_bytes(pdf_source)
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        
        full_text_pages: List[str] = []
        image_base64_pages: List[str] = []
        
        is_handwritten_scanned = False
        total_text_length = 0

        for page_num in range(len(doc)):
            page = doc[page_num]
            text = page.get_text("text").strip()
            total_text_length += len(text)
            if text:
                full_text_pages.append(f"--- Page {page_num + 1} ---\n{text}")

        # If text per page is extremely low (< 30 chars/page), treat as handwritten/scanned PDF
        if len(doc) > 0 and (total_text_length / len(doc)) < 30:
            is_handwritten_scanned = True

        # If scanned or handwritten, render pages as JPEG images for Vision API
        if is_handwritten_scanned or len(full_text_pages) == 0:
            for page_num in range(len(doc)):
                page = doc[page_num]
                pix = page.get_pixmap(dpi=150)  # Render page image at 150 DPI
                img_bytes = pix.tobytes("jpeg")
                img_b64 = base64.b64encode(img_bytes).decode("utf-8")
                image_base64_pages.append(img_b64)

        combined_text = "\n\n".join(full_text_pages) if full_text_pages else ""
        return combined_text, image_base64_pages

    except Exception as e:
        logger.error(f"Failed to parse PDF submission: {e}")
        return f"[PDF Extraction Error: {str(e)}]", []
