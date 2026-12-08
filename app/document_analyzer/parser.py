from pathlib import Path

from pypdf import PdfReader
from docx import Document


def parse_pdf(file_path: str) -> str:
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    reader = PdfReader(str(path))

    pages = []

    for page_number, page in enumerate(reader.pages, start=1):
        content = page.extract_text() or ""

        pages.append(
            f"[Page {page_number}]\n{content}"
        )

    return "\n\n".join(pages)


def parse_text(file_path: str) -> str:
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    return path.read_text(
        encoding="utf-8",
        errors="replace"
    )


def parse_docx(file_path: str) -> str:
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    document = Document(str(path))

    paragraphs = [
        paragraph.text
        for paragraph in document.paragraphs
        if paragraph.text.strip()
    ]

    return "\n".join(paragraphs)


def parse_document(file_path: str) -> str:
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    extension = path.suffix.lower()

    if extension == ".pdf":
        return parse_pdf(str(path))

    if extension == ".txt":
        return parse_text(str(path))

    if extension == ".docx":
        return parse_docx(str(path))

    raise ValueError(
        f"Unsupported document format: {extension}"
    )