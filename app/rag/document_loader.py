
from pathlib import Path

import pandas as pd
from docx import Document
from pypdf import PdfReader


SUPPORTED_EXTENSIONS = {
    ".pdf",
    ".docx",
    ".txt",
    ".csv",
}


def load_pdf(file_path: Path) -> str:
    reader = PdfReader(str(file_path))

    pages = []

    for page_number, page in enumerate(reader.pages, start=1):
        content = page.extract_text() or ""

        if content.strip():
            pages.append(
                f"[Page {page_number}]\n{content}"
            )

    return "\n\n".join(pages)


def load_docx(file_path: Path) -> str:
    document = Document(str(file_path))

    paragraphs = [
        paragraph.text
        for paragraph in document.paragraphs
        if paragraph.text.strip()
    ]

    return "\n".join(paragraphs)


def load_txt(file_path: Path) -> str:
    return file_path.read_text(
        encoding="utf-8",
        errors="replace"
    )


def load_csv(file_path: Path) -> str:
    dataframe = pd.read_csv(file_path)

    return dataframe.to_string(index=False)


def load_document(file_path: str) -> dict:
    """
    Load PDF, DOCX, TXT, or CSV document.

    Returns:
        {
            "file_name": str,
            "file_type": str,
            "content": str,
            "metadata": dict
        }
    """

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(
            f"Document not found: {path}"
        )

    extension = path.suffix.lower()

    if extension not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            f"Unsupported file format: {extension}"
        )

    if extension == ".pdf":
        content = load_pdf(path)

    elif extension == ".docx":
        content = load_docx(path)

    elif extension == ".txt":
        content = load_txt(path)

    elif extension == ".csv":
        content = load_csv(path)

    else:
        raise ValueError("Unsupported document format")

    if not content.strip():
        raise ValueError("Document contains no readable text")

    return {
        "file_name": path.name,
        "file_type": extension.lstrip("."),
        "content": content,
        "metadata": {
            "source": path.name,
            "file_path": str(path),
            "file_type": extension.lstrip("."),
        },
    }
