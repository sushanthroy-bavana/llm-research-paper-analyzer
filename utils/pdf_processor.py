
import fitz
import re
from typing import Dict, List, Any


def extract_pdf_content(pdf_file) -> Dict[str, Any]:
    """
    Extract text and metadata from an uploaded research paper PDF.
    """

    try:
        pdf_bytes = pdf_file.read()

        if not pdf_bytes:
            raise ValueError("The uploaded PDF is empty.")

        document = fitz.open(stream=pdf_bytes, filetype="pdf")

        if document.page_count == 0:
            raise ValueError("The PDF contains no pages.")

        extracted_pages = []

        for page_number, page in enumerate(document):
            text = page.get_text("text")

            if text.strip():
                extracted_pages.append(text)

        full_text = "\n\n".join(extracted_pages)

        if len(full_text.strip()) < 100:
            raise ValueError(
                "Very little text was extracted. "
                "This PDF may be scanned or image-based."
            )

        metadata = document.metadata or {}

        title = metadata.get("title", "").strip()
        authors = metadata.get("author", "").strip()

        if not title:
            title = extract_title(full_text)

        if not authors:
            authors = extract_authors(full_text)

        abstract = extract_abstract(full_text)

        page_count = document.page_count

        document.close()

        return {
            "title": title,
            "authors": authors,
            "abstract": abstract,
            "full_text": full_text,
            "page_count": page_count,
            "word_count": len(full_text.split()),
            "status": "success"
        }

    except fitz.FileDataError:
        raise ValueError("Invalid or corrupted PDF file.")

    except Exception as error:
        raise ValueError(f"PDF processing failed: {error}")


def extract_title(text: str) -> str:
    """
    Extract a probable research paper title.
    """

    lines = [
        line.strip()
        for line in text.splitlines()
        if line.strip()
    ]

    for line in lines[:15]:

        if len(line) > 15 and len(line) < 250:

            if not re.search(
                r"^(abstract|introduction|keywords|authors)$",
                line,
                re.IGNORECASE
            ):
                return line

    return "Title not identified"


def extract_authors(text: str) -> str:
    """
    Basic author extraction fallback.
    """

    lines = [
        line.strip()
        for line in text.splitlines()
        if line.strip()
    ]

    for index, line in enumerate(lines[:15]):

        if re.search(r"@|university|department|institute",
                     line, re.IGNORECASE):

            if index > 0:
                return lines[index - 1]

    return "Authors not identified"


def extract_abstract(text: str) -> str:
    """
    Extract the abstract section.
    """

    patterns = [
        r"(?is)\babstract\b\s*[:\-]?\s*(.*?)(?=\n\s*(?:keywords|index terms|1\.?\s+introduction|introduction)\b)",
        r"(?is)\babstract\b\s*[:\-]?\s*(.*?)(?=\n\s*\n)"
    ]

    for pattern in patterns:

        match = re.search(pattern, text)

        if match:
            abstract = match.group(1).strip()

            if len(abstract) > 30:
                return abstract

    return "Abstract not identified"


def validate_pdf_file(pdf_file) -> bool:
    """
    Check whether the uploaded file is a PDF.
    """

    if pdf_file is None:
        return False

    if not pdf_file.name.lower().endswith(".pdf"):
        return False

    return True

