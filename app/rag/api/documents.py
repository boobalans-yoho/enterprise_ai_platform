from pathlib import Path
import hashlib
import shutil
import uuid

from fastapi import APIRouter, UploadFile, File, HTTPException, Depends, Request
from sqlalchemy.orm import Session

from app.database import get_db
from app.rag.documents import Document

router = APIRouter(prefix="/documents", tags=["Documents"])

DOCUMENT_DIR = Path("data/documents")
DOCUMENT_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_EXTENSIONS = {".pdf", ".txt", ".docx", ".csv"}


def calculate_file_hash(file_path: Path) -> str:
    sha256 = hashlib.sha256()
    with file_path.open("rb") as file:
        for block in iter(lambda: file.read(1024 * 1024), b""):
            sha256.update(block)
    return sha256.hexdigest()


@router.post("/upload")
async def upload_document(
    request: Request,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    extension = Path(file.filename or "").suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail="Unsupported file format")

    safe_name = f"{uuid.uuid4().hex}{extension}"
    destination = DOCUMENT_DIR / safe_name

    try:
        with destination.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        uploaded_hash = calculate_file_hash(destination)

        # Lightweight upload mode for apps/tests without an initialized RAG pipeline
        if not hasattr(request.app.state, "rag_pipeline"):
            return {
                "status": "uploaded",
                "filename": file.filename,
                "stored_as": safe_name,
            }

        for existing in db.query(Document).all():
            existing_path = Path(existing.file_path)

            if not existing_path.is_absolute():
                existing_path = Path.cwd() / existing_path

            if existing_path.is_file():
                if calculate_file_hash(existing_path) == uploaded_hash:
                    destination.unlink(missing_ok=True)
                    return {
                        "status": "duplicate",
                        "message": "Duplicate upload prevented",
                        "document_id": existing.id,
                        "filename": existing.file_name,
                        "database_saved": False,
                        "duplicate_prevented": True,
                    }

        document = Document(
            file_name=file.filename,
            stored_name=safe_name,
            file_type=extension.lstrip("."),
            file_path=str(destination),
            status="uploaded",
        )

        db.add(document)
        db.commit()
        db.refresh(document)

        try:
            pipeline = request.app.state.rag_pipeline
            indexing_result = pipeline.ingest_document(str(destination))
            pipeline.save()

            document.status = "indexed"
            db.commit()

        except Exception as exc:
            db.rollback()
            destination.unlink(missing_ok=True)
            raise HTTPException(
                status_code=500,
                detail=f"Document indexing failed: {str(exc)}"
            )

        return {
            "status": "indexed",
            "document_id": document.id,
            "filename": document.file_name,
            "stored_as": document.stored_name,
            "database_saved": True,
            "indexing": indexing_result,
        }

    except HTTPException:
        raise

    except Exception:
        db.rollback()
        destination.unlink(missing_ok=True)
        raise

    finally:
        await file.close()
