import pdfplumber
from pdf2image import convert_from_path
import pytesseract
from pathlib import Path


def extract_text_from_pdf(pdf_path: str) -> str:
    """
    Extract all text from a PDF.
    Strategy: try pdfplumber first (fast, free).
    If text is sparse (<50 chars per page on average), fall back to OCR.
    """
    path = Path(pdf_path)
    if not path.exists():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    # Attempt 1: Direct text extraction (fast, works on digital PDFs)
    text = _extract_with_pdfplumber(pdf_path)

    # if we got less than 50 chars per page, the PDF is likely scanned
    num_pages = _count_pages(pdf_path)
    avg_chars = len(text.strip()) / max(num_pages, 1)

    if avg_chars < 50:
        # Attempt 2: OCR (slower, works on scanned/image PDFs)
        text = _extract_with_ocr(pdf_path)

    return text.strip()


def _extract_with_pdfplumber(pdf_path: str) -> str:
    text_parts = []
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text() or ""
            text_parts.append(page_text)
    return "\n\n".join(text_parts)


def _extract_with_ocr(pdf_path: str) -> str:
    """Convert PDF pages to images, then run Tesseract OCR on each."""
    images = convert_from_path(pdf_path, dpi=200)
    text_parts = []
    for i, image in enumerate(images):
        page_text = pytesseract.image_to_string(image, lang="eng")
        text_parts.append(f"--- Page {i+1} ---\n{page_text}")
    return "\n\n".join(text_parts)


def _count_pages(pdf_path: str) -> int:
    with pdfplumber.open(pdf_path) as pdf:
        return len(pdf.pages)