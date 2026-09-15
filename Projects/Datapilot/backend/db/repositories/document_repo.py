from backend.db.document_model import Document


def create_document(db, filename: str, file_path: str, content_type: str,
                    file_size: int, dataset_id: str = None, chunks_count: int = None) -> Document:
    doc = Document(
        filename=filename,
        file_path=file_path,
        content_type=content_type,
        file_size=file_size,
        dataset_id=dataset_id,
        chunks_count=chunks_count,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return doc


def list_documents(db, dataset_id: str = None) -> list[Document]:
    q = db.query(Document)
    if dataset_id:
        q = q.filter(Document.dataset_id == dataset_id)
    return q.order_by(Document.created_at.desc()).all()


def get_document(db, document_id: str) -> Document | None:
    return db.query(Document).filter(Document.id == document_id).first()


def get_document_by_filename(db, filename: str) -> Document | None:
    return db.query(Document).filter(Document.filename == filename).first()


def delete_document(db, document_id: str) -> bool:
    doc = get_document(db, document_id)
    if doc:
        db.delete(doc)
        db.commit()
        return True
    return False
