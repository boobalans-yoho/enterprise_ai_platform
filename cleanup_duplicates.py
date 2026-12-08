from pathlib import Path
import hashlib

from app.database import SessionLocal
from app.rag.documents import Document
from app.rag.pipeline import RAGPipeline

folder = Path("data/documents")
db = SessionLocal()

def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()

try:
    pdfs = list(folder.glob("*.pdf"))
    rows = db.query(Document).order_by(Document.created_at.asc()).all()

    if not pdfs or not rows:
        raise RuntimeError("PDF files or database records missing")

    hashes = {sha(p) for p in pdfs}
    if len(hashes) != 1:
        raise RuntimeError("PDF hashes differ. Cleanup cancelled.")

    canonical = next(
        (Path(r.file_path) for r in rows if Path(r.file_path).is_file()),
        None
    )
    if canonical is None:
        raise RuntimeError("No valid database PDF found")

    canonical = canonical.resolve()

    print("Rebuilding fresh RAG index...")
    pipeline = RAGPipeline()
    result = pipeline.ingest_document(str(canonical))
    pipeline.save()
    print("INDEX:", result)
    print("STATS:", pipeline.get_stats())

    # Keep only the database record matching the canonical file.
    for row in rows:
        row_path = Path(row.file_path).resolve()
        if row_path != canonical:
            db.delete(row)

    db.commit()
    print("Database cleanup: SUCCESS")

    # Remove duplicate and unregistered PDF copies.
    removed = 0
    for pdf in pdfs:
        if pdf.resolve() != canonical:
            pdf.unlink()
            removed += 1

    print("Duplicate PDFs removed:", removed)
    print("Canonical PDF kept:", canonical.name)
    print("CLEANUP SUCCESS")

except Exception:
    db.rollback()
    raise

finally:
    db.close()
