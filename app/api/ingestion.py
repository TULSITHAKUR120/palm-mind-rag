
from pathlib import Path

from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from sqlalchemy.orm import Session

from app.database.db import get_db
from app.database.models import Document

from app.services.document_service import extract_text
from app.services.chunking import fixed_size_chunk, recursive_chunk
from app.services.embeddings import generate_embeddings
from app.services.vector_store import create_collection, store_embeddings


router = APIRouter(
    prefix="/documents",
    tags=["Document Ingestion"]
)

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)


@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    chunking_strategy: str = "recursive",
    db: Session = Depends(get_db)
):
    # 1. Validate file extension
    extension = Path(file.filename).suffix.lower()

    if extension not in [".pdf", ".txt"]:
        raise HTTPException(
            status_code=400,
            detail="Only PDF and TXT files are supported."
        )

    # 2. Save uploaded file
    file_path = UPLOAD_DIR / Path(file.filename).name

    try:
        content = await file.read()
        file_path.write_bytes(content)

        # 3. Extract text
        extracted_text = extract_text(file_path)

        # 4. Select chunking strategy
        if chunking_strategy == "fixed":
            chunks = fixed_size_chunk(extracted_text)

        elif chunking_strategy == "recursive":
            chunks = recursive_chunk(extracted_text)

        else:
            raise HTTPException(
                status_code=400,
                detail="Invalid chunking strategy. Use fixed or recursive."
            )

        # 5. Generate embeddings
        embeddings = generate_embeddings(chunks)

        # 6. Create Qdrant collection
        create_collection()

        # 7. Store embeddings in Qdrant
        stored_count = store_embeddings(
            chunks,
            embeddings,
            file.filename
        )

        # 8. Save document metadata in SQLite
        document = Document(
            filename=file.filename,
            file_type=extension.replace(".", ""),
            chunking_strategy=chunking_strategy
        )

        db.add(document)
        db.commit()
        db.refresh(document)

        # 9. Return result
        return {
            "message": "Document uploaded successfully!",
            "document_id": document.id,
            "filename": file.filename,
            "chunking_strategy": chunking_strategy,
            "total_characters": len(extracted_text),
            "total_chunks": len(chunks),
            "vectors_stored": stored_count,
            "chunks": chunks
        }

    except HTTPException:
        raise

    except Exception as error:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )

    finally:
        await file.close()
