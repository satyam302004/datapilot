from backend.db.models import ModelMetadata


def create_model_metadata(db, experiment_id: str, dataset_id: str, model_name: str,
                          problem_type: str, target_column: str, metrics: dict,
                          artifact_path: str) -> ModelMetadata:
    meta = ModelMetadata(
        experiment_id=experiment_id,
        dataset_id=dataset_id,
        model_name=model_name,
        problem_type=problem_type,
        target_column=target_column,
        metrics=metrics,
        artifact_path=artifact_path,
    )
    db.add(meta)
    db.commit()
    db.refresh(meta)
    return meta


def get_by_experiment(db, experiment_id: str) -> ModelMetadata | None:
    return db.query(ModelMetadata).filter(ModelMetadata.experiment_id == experiment_id).first()


def get_by_id(db, metadata_id: str) -> ModelMetadata | None:
    return db.query(ModelMetadata).filter(ModelMetadata.id == metadata_id).first()


def update_shap_path(db, model_id: str, shap_path: str):
    meta = db.query(ModelMetadata).filter(ModelMetadata.experiment_id == model_id).first()
    if meta:
        meta.shap_global_path = shap_path
        db.commit()
