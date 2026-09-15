"""
Experiment Repository — CRUD for Experiment records.
"""

from sqlalchemy.orm import Session

from backend.db.models import Experiment


def create_experiment(db: Session, **kwargs) -> Experiment:
    exp = Experiment(**kwargs)
    db.add(exp)
    db.commit()
    db.refresh(exp)
    return exp


def get_experiment(db: Session, experiment_id: str) -> Experiment | None:
    return db.query(Experiment).filter(Experiment.id == experiment_id).first()


def list_experiments(db: Session, skip: int = 0, limit: int = 100) -> list[Experiment]:
    return db.query(Experiment).order_by(Experiment.created_at.desc()).offset(skip).limit(limit).all()


def count_experiments(db: Session) -> int:
    return db.query(Experiment).count()


def delete_experiment(db: Session, experiment_id: str) -> bool:
    exp = get_experiment(db, experiment_id)
    if not exp:
        return False
    db.delete(exp)
    db.commit()
    return True


def best_accuracy(db: Session) -> float:
    exps = db.query(Experiment).all()
    best = 0.0
    for e in exps:
        if e.metrics and isinstance(e.metrics, dict):
            acc = e.metrics.get("accuracy", 0)
            if acc > best:
                best = acc
    return best
