from pathlib import Path

import pandas as pd
from pypdf import PdfReader


def load_csv(file_path: str) -> pd.DataFrame:
    return pd.read_csv(file_path)


def load_excel(file_path: str) -> pd.DataFrame:
    return pd.read_excel(file_path)


def load_json(file_path: str) -> pd.DataFrame:
    return pd.read_json(file_path)


def load_pdf(file_path: str) -> str:
    reader = PdfReader(file_path)

    pages = []

    for page_number, page in enumerate(reader.pages, start=1):
        content = page.extract_text() or ""

        pages.append(
            f"[Page {page_number}]\n{content}"
        )

    return "\n\n".join(pages)


def load_text(file_path: str) -> str:
    return Path(file_path).read_text(
        encoding="utf-8",
        errors="replace"
    )


def load_file(file_path: str):
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(
            f"File not found: {file_path}"
        )

    extension = path.suffix.lower()

    loaders = {
        ".csv": load_csv,
        ".xlsx": load_excel,
        ".xls": load_excel,
        ".json": load_json,
        ".pdf": load_pdf,
        ".txt": load_text,
    }

    loader = loaders.get(extension)

    if loader is None:
        raise ValueError(
            f"Unsupported file format: {extension}"
        )

    return loader(str(path))