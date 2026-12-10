"""
Experiment Service — bridges API layer and DB for experiments.
"""

from sqlalchemy.orm import Session

from backend.db.repositories import experiment_repo


def log_experiment(
    db: Session,
    model_id: str,
    dataset_name: str,
    model_type: str,
    problem_type: str,
    metrics: dict,
    params: dict,
    feature_columns: list,
    target_column: str,
    dataset_id: str | None = None,
) -> dict:
    """Create a persistent experiment record.

    Sets the Experiment's primary key to model_id (not just the separate
    model_id column) so a model_id can always be used to look the
    experiment back up directly by id — needed for XAI, decision
    intelligence and ModelMetadata lookups that are keyed by model_id.
    """
    exp = experiment_repo.create_experiment(
        db,
        id=model_id,
        model_id=model_id,
        dataset_id=dataset_id,
        dataset_name=dataset_name,
        model_type=model_type,
        problem_type=problem_type,
        metrics=metrics,
        params=params,
        feature_columns=feature_columns,
        target_column=target_column,
    )
    return _exp_to_dict(exp)


def list_experiments(db: Session) -> list[dict]:
    return [_exp_to_dict(e) for e in experiment_repo.list_experiments(db)]


def get_experiment(db: Session, experiment_id: str) -> dict | None:
    exp = experiment_repo.get_experiment(db, experiment_id)
    return _exp_to_dict(exp) if exp else None


def delete_experiment(db: Session, experiment_id: str) -> bool:
    return experiment_repo.delete_experiment(db, experiment_id)


def count_experiments(db: Session) -> int:
    return experiment_repo.count_experiments(db)


def best_accuracy(db: Session) -> float:
    return experiment_repo.best_accuracy(db)


def _exp_to_dict(exp) -> dict:
    return {
        "id": exp.id,
        "model_id": exp.model_id,
        "dataset_id": exp.dataset_id,
        "dataset_name": exp.dataset_name,
        "model_type": exp.model_type,
        "problem_type": exp.problem_type,
        "metrics": exp.metrics or {},
        "params": exp.params or {},
        "feature_columns": exp.feature_columns or [],
        "target_column": exp.target_column or "",
        "created_at": exp.created_at.isoformat() if exp.created_at else "",
        "tags": exp.tags or [],
        "notes": exp.notes or "",
    }
