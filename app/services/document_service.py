
from pathlib import Path
import pymupdf


def extract_text_from_pdf(file_path: Path) -> str:
    """Extract text from a PDF document."""

    text = ""

    with pymupdf.open(file_path) as pdf:
        for page in pdf:
            text += page.get_text() + "\n"

    return text.strip()


def extract_text_from_txt(file_path: Path) -> str:
    """Extract text from a TXT document."""

    return file_path.read_text(encoding="utf-8").strip()


def extract_text(file_path: Path) -> str:
    """Extract text based on the document file type."""

    extension = file_path.suffix.lower()

    if extension == ".pdf":
        text = extract_text_from_pdf(file_path)

    elif extension == ".txt":
        text = extract_text_from_txt(file_path)

    else:
        raise ValueError("Only PDF and TXT files are supported.")

    if not text:
        raise ValueError("The uploaded document contains no extractable text.")

    return text
