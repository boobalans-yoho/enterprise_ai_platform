from pathlib import Path

import pandas as pd
import pytest
from docx import Document

import app.rag.document_loader as loader


def test_load_pdf_extracts_pages_and_skips_empty(monkeypatch, tmp_path):
    class FakePage:
        def __init__(self, content):
            self.content = content

        def extract_text(self):
            return self.content

    class FakeReader:
        def __init__(self, path):
            self.pages = [
                FakePage("First page content"),
                FakePage("   "),
                FakePage(None),
                FakePage("Last page content"),
            ]

    monkeypatch.setattr(loader, "PdfReader", FakeReader)

    result = loader.load_pdf(tmp_path / "sample.pdf")

    assert "[Page 1]\nFirst page content" in result
    assert "[Page 4]\nLast page content" in result
    assert "[Page 2]" not in result
    assert "[Page 3]" not in result


def test_load_docx_extracts_nonempty_paragraphs(tmp_path):
    path = tmp_path / "sample.docx"

    document = Document()
    document.add_paragraph("First paragraph")
    document.add_paragraph("   ")
    document.add_paragraph("Second paragraph")
    document.save(path)

    result = loader.load_docx(path)

    assert result == "First paragraph\nSecond paragraph"


def test_load_txt_reads_utf8_file(tmp_path):
    path = tmp_path / "sample.txt"
    path.write_text("Hello AI Platform", encoding="utf-8")

    assert loader.load_txt(path) == "Hello AI Platform"


def test_load_txt_replaces_invalid_utf8(tmp_path):
    path = tmp_path / "invalid.txt"
    path.write_bytes(b"Hello \xff World")

    result = loader.load_txt(path)

    assert "\ufffd" in result


def test_load_csv_formats_dataframe(tmp_path):
    path = tmp_path / "sample.csv"
    path.write_text("name,age\nArun,25\nBala,30\n", encoding="utf-8")

    result = loader.load_csv(path)

    assert "Arun" in result
    assert "Bala" in result
    assert "25" in result
    assert "30" in result


def test_load_document_txt_success(tmp_path):
    path = tmp_path / "notes.txt"
    path.write_text("Enterprise AI Platform", encoding="utf-8")

    result = loader.load_document(str(path))

    assert result["file_name"] == "notes.txt"
    assert result["file_type"] == "txt"
    assert result["content"] == "Enterprise AI Platform"
    assert result["metadata"]["source"] == "notes.txt"
    assert result["metadata"]["file_path"] == str(path)
    assert result["metadata"]["file_type"] == "txt"


def test_load_document_csv_success(tmp_path):
    path = tmp_path / "data.csv"
    path.write_text("id,name\n1,Arun\n", encoding="utf-8")

    result = loader.load_document(str(path))

    assert result["file_type"] == "csv"
    assert "Arun" in result["content"]


def test_load_document_docx_success(tmp_path):
    path = tmp_path / "report.docx"

    document = Document()
    document.add_paragraph("Document content")
    document.save(path)

    result = loader.load_document(str(path))

    assert result["file_type"] == "docx"
    assert result["content"] == "Document content"


def test_load_document_pdf_success(monkeypatch, tmp_path):
    path = tmp_path / "report.pdf"
    path.touch()

    class FakePage:
        def extract_text(self):
            return "PDF document content"

    class FakeReader:
        def __init__(self, file_path):
            self.pages = [FakePage()]

    monkeypatch.setattr(loader, "PdfReader", FakeReader)

    result = loader.load_document(str(path))

    assert result["file_type"] == "pdf"
    assert "PDF document content" in result["content"]


def test_load_document_file_not_found(tmp_path):
    path = tmp_path / "missing.txt"

    with pytest.raises(FileNotFoundError, match="Document not found"):
        loader.load_document(str(path))


def test_load_document_unsupported_extension(tmp_path):
    path = tmp_path / "sample.xlsx"
    path.write_text("data", encoding="utf-8")

    with pytest.raises(ValueError, match="Unsupported file format"):
        loader.load_document(str(path))


@pytest.mark.parametrize("extension", [".txt", ".csv", ".docx", ".pdf"])
def test_load_document_rejects_empty_content(monkeypatch, tmp_path, extension):
    path = tmp_path / f"empty{extension}"
    path.touch()

    if extension == ".txt":
        monkeypatch.setattr(loader, "load_txt", lambda path: "")
    elif extension == ".csv":
        monkeypatch.setattr(loader, "load_csv", lambda path: "")
    elif extension == ".docx":
        monkeypatch.setattr(loader, "load_docx", lambda path: "")
    else:
        monkeypatch.setattr(loader, "load_pdf", lambda path: "")

    with pytest.raises(ValueError, match="Document contains no readable text"):
        loader.load_document(str(path))

def test_load_document_unexpected_supported_extension(tmp_path, monkeypatch):
    path = tmp_path / "sample.xyz"
    path.write_text("test", encoding="utf-8")

    monkeypatch.setattr(
        loader,
        "SUPPORTED_EXTENSIONS",
        loader.SUPPORTED_EXTENSIONS | {".xyz"}
    )

    with pytest.raises(ValueError, match="Unsupported document format"):
        loader.load_document(str(path))
