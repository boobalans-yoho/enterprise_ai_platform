from fastapi import FastAPI
from fastapi.testclient import TestClient
from pathlib import Path
from unittest.mock import patch

import pytest

import app.rag.api.documents as documents


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(documents, "DOCUMENT_DIR", tmp_path)

    app = FastAPI()
    app.include_router(documents.router)

    return TestClient(app), tmp_path


def test_upload_txt_success(client):
    test_client, upload_dir = client

    response = test_client.post(
        "/documents/upload",
        files={"file": ("notes.txt", b"Hello AI Platform", "text/plain")}
    )

    assert response.status_code == 200

    data = response.json()
    assert data["status"] == "uploaded"
    assert data["filename"] == "notes.txt"
    assert data["stored_as"].endswith(".txt")

    saved_file = upload_dir / data["stored_as"]
    assert saved_file.exists()
    assert saved_file.read_bytes() == b"Hello AI Platform"


@pytest.mark.parametrize("filename", [
    "report.pdf",
    "document.docx",
    "data.csv",
    "notes.TXT",
])
def test_upload_supported_extensions(client, filename):
    test_client, upload_dir = client

    response = test_client.post(
        "/documents/upload",
        files={"file": (filename, b"sample content", "application/octet-stream")}
    )

    assert response.status_code == 200
    assert response.json()["status"] == "uploaded"
    assert len(list(upload_dir.iterdir())) == 1


def test_upload_rejects_unsupported_extension(client):
    test_client, upload_dir = client

    response = test_client.post(
        "/documents/upload",
        files={"file": ("malware.exe", b"not allowed", "application/octet-stream")}
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Unsupported file format"
    assert list(upload_dir.iterdir()) == []


def test_upload_closes_file_after_success(client):
    test_client, _ = client

    with patch.object(documents.shutil, "copyfileobj", wraps=documents.shutil.copyfileobj) as copy_mock:
        response = test_client.post(
            "/documents/upload",
            files={"file": ("close.txt", b"close test", "text/plain")}
        )

    assert response.status_code == 200
    copy_mock.assert_called_once()


def test_upload_closes_file_when_copy_fails(client):
    test_client, _ = client

    with patch.object(
        documents.shutil,
        "copyfileobj",
        side_effect=OSError("Simulated write failure")
    ):
        with pytest.raises(OSError, match="Simulated write failure"):
            test_client.post(
                "/documents/upload",
                files={"file": ("failure.txt", b"test", "text/plain")}
            )


def test_upload_prevents_duplicate_document(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    monkeypatch.setattr(documents, "DOCUMENT_DIR", tmp_path)

    existing_file = tmp_path / "existing.txt"
    existing_file.write_bytes(b"same content")

    existing_document = SimpleNamespace(
        file_path=str(existing_file),
        id=123,
        file_name="existing.txt",
    )

    class FakeDB:
        def query(self, model):
            return self

        def all(self):
            return [existing_document]

    fake_db = FakeDB()

    app = FastAPI()
    app.include_router(documents.router)
    app.state.rag_pipeline = object()

    app.dependency_overrides[documents.get_db] = lambda: fake_db

    client = TestClient(app)

    response = client.post(
        "/documents/upload",
        files={
            "file": (
                "duplicate.txt",
                b"same content",
                "text/plain",
            )
        },
    )

    assert response.status_code == 200
    data = response.json()

    assert data["status"] == "duplicate"
    assert data["document_id"] == 123
    assert data["duplicate_prevented"] is True
    assert existing_file.exists()
    assert len(list(tmp_path.iterdir())) == 1


def test_upload_duplicate_with_relative_existing_path(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(documents, "DOCUMENT_DIR", tmp_path)

    existing_file = tmp_path / "existing.txt"
    existing_file.write_bytes(b"same content")

    existing_document = SimpleNamespace(
        file_path="existing.txt",
        id=456,
        file_name="existing.txt",
    )

    class FakeDB:
        def query(self, model):
            return self

        def all(self):
            return [existing_document]

    app = FastAPI()
    app.include_router(documents.router)
    app.state.rag_pipeline = object()
    app.dependency_overrides[documents.get_db] = lambda: FakeDB()

    client = TestClient(app)

    response = client.post(
        "/documents/upload",
        files={"file": ("duplicate.txt", b"same content", "text/plain")},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "duplicate"
    assert response.json()["document_id"] == 456
    assert len(list(tmp_path.iterdir())) == 1
