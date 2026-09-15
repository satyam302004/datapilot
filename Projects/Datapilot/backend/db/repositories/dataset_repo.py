"""
Dataset Repository — CRUD for Dataset records.
"""

from sqlalchemy.orm import Session

from backend.db.models import Dataset, DatasetVersion


def create_dataset(db: Session, **kwargs) -> Dataset:
    ds = Dataset(**kwargs)
    db.add(ds)
    db.commit()
    db.refresh(ds)
    return ds


def get_dataset(db: Session, dataset_id: str) -> Dataset | None:
    return db.query(Dataset).filter(Dataset.id == dataset_id).first()


def list_datasets(db: Session, skip: int = 0, limit: int = 100) -> list[Dataset]:
    return db.query(Dataset).order_by(Dataset.created_at.desc()).offset(skip).limit(limit).all()


def count_datasets(db: Session) -> int:
    return db.query(Dataset).count()


def update_dataset(db: Session, dataset_id: str, **kwargs) -> Dataset | None:
    ds = get_dataset(db, dataset_id)
    if not ds:
        return None
    for k, v in kwargs.items():
        setattr(ds, k, v)
    db.commit()
    db.refresh(ds)
    return ds


def delete_dataset(db: Session, dataset_id: str) -> bool:
    ds = get_dataset(db, dataset_id)
    if not ds:
        return False
    db.delete(ds)
    db.commit()
    return True


def create_version(db: Session, **kwargs) -> DatasetVersion:
    v = DatasetVersion(**kwargs)
    db.add(v)
    db.commit()
    db.refresh(v)
    return v
