"""
Decision Service — Orchestration layer for Decision Intelligence.
"""

import numpy as np
import pandas as pd

from backend.stores import datasets, trained_models
from backend.core.decision_engine import DecisionEngine
from backend.core.recommendation_engine import RecommendationEngine
from backend.core.model_storage import load_model
from backend.core.model_pipeline import unwrap_pipeline, transform_features
from backend.db.repositories import experiment_repo, model_metadata_repo


def _load_dataset(dataset_id: str) -> pd.DataFrame:
    if dataset_id not in datasets:
        raise ValueError(f"Dataset '{dataset_id}' not found in memory")
    return datasets[dataset_id]["df"]


def _get_target_column(dataset_id: str, model_id: str = None, db=None) -> str | None:
    """Resolve the target column for a dataset."""
    ds = datasets.get(dataset_id, {})
    target = ds.get("target_column")
    if target:
        return target

    # Try to get from experiment metadata
    if db and model_id:
        exp = experiment_repo.get_experiment(db, model_id)
        if exp and exp.target_column:
            return exp.target_column

    # Heuristic: if "target" column exists, use it
    df = datasets[dataset_id]["df"]
    if "target" in df.columns:
        return "target"

    # Heuristic: use last column
    return df.columns[-1]


def _load_model_obj(model_id: str, db=None):
    if model_id in trained_models:
        return trained_models[model_id]

    if db:
        meta = model_metadata_repo.get_by_experiment(db, model_id)
        if meta and meta.artifact_path:
            return load_model(meta.artifact_path)

    raise ValueError(f"Model '{model_id}' not found")


def _get_model_info(model_id: str, db=None) -> dict:
    if db:
        exp = experiment_repo.get_experiment(db, model_id)
        if exp:
            return {
                "model_name": exp.model_type,
                "model_type": exp.model_type,
                "problem_type": exp.problem_type,
                "target_column": exp.target_column,
                "feature_columns": exp.feature_columns or [],
                "metrics": exp.metrics or {},
            }
    return {"model_name": "Unknown", "model_type": "Unknown", "problem_type": "classification"}


# ------------------------------------------------------------------
# Prediction insights
# ------------------------------------------------------------------

def prediction_insights(dataset_id: str, model_id: str, sample_index: int = 0,
                        feature_columns: list | None = None) -> dict:
    df = _load_dataset(dataset_id)
    model = _load_model_obj(model_id)

    if sample_index < 0 or sample_index >= len(df):
        raise ValueError(f"sample_index {sample_index} out of range (0-{len(df)-1})")

    target = _get_target_column(dataset_id, model_id)
    feature_cols = feature_columns or [c for c in df.columns if c != target]
    X = df[feature_cols]

    row = X.iloc[[sample_index]]
    prediction = model.predict(row)[0]
    result = {"prediction": prediction, "sample_index": sample_index}

    proba = None
    if hasattr(model, "predict_proba"):
        proba = model.predict_proba(row)[0]
        result["probabilities"] = [round(float(p), 4) for p in proba]
        result["confidence"] = round(float(max(proba)), 4)

    problem_type = _detect_problem_type(model)

    if problem_type == "classification":
        batch_pred = model.predict(X)
        insights = DecisionEngine.classification_insights(
            batch_pred, proba if hasattr(model, "predict_proba") and len(X) <= 1000 else None
        )
    else:
        batch_pred = model.predict(X)
        insights = DecisionEngine.regression_insights(batch_pred)

    result["insights"] = insights
    result["problem_type"] = problem_type
    return result


# ------------------------------------------------------------------
# Risk assessment
# ------------------------------------------------------------------

def risk_assessment(dataset_id: str, model_id: str, sample_index: int = 0) -> dict:
    df = _load_dataset(dataset_id)
    model = _load_model_obj(model_id)

    if sample_index < 0 or sample_index >= len(df):
        raise ValueError(f"sample_index {sample_index} out of range (0-{len(df)-1})")

    target = _get_target_column(dataset_id, model_id)
    feature_cols = [c for c in df.columns if c != target]
    X = df[feature_cols]

    row = X.iloc[[sample_index]]
    prediction = model.predict(row)[0]

    proba = None
    if hasattr(model, "predict_proba"):
        proba = model.predict_proba(row)[0]

    problem_type = _detect_problem_type(model)

    if problem_type == "classification" and proba is not None:
        max_prob = float(max(proba))
        risk = DecisionEngine.risk_score(max_prob, uncertainty=1 - max_prob)
    else:
        batch_pred = model.predict(X)
        std = float(np.std(batch_pred))
        pred_val = float(prediction)
        outlier = DecisionEngine._detect_outlier_count(batch_pred) > 0
        risk = DecisionEngine.risk_score(
            probability=min(abs(pred_val) / (abs(pred_val) + 1), 1.0),
            uncertainty=min(std / (abs(pred_val) + 1e-6), 1.0),
            outlier_flag=outlier,
        )

    return {
        "prediction": prediction,
        "risk": risk,
        "problem_type": problem_type,
        "sample_index": sample_index,
    }


# ------------------------------------------------------------------
# What-if analysis
# ------------------------------------------------------------------

def what_if_analysis(dataset_id: str, model_id: str, sample_index: int,
                     modified_features: dict) -> dict:
    df = _load_dataset(dataset_id)
    model = _load_model_obj(model_id)

    if sample_index < 0 or sample_index >= len(df):
        raise ValueError(f"sample_index {sample_index} out of range (0-{len(df)-1})")

    target = _get_target_column(dataset_id, model_id)
    feature_cols = [c for c in df.columns if c != target]

    for f in modified_features:
        if f not in feature_cols:
            raise ValueError(f"Feature '{f}' not found in dataset. Available: {feature_cols}")

    original_row = df.iloc[sample_index].to_dict()
    problem_type = _detect_problem_type(model)

    return DecisionEngine.what_if(model, original_row, modified_features, feature_cols, problem_type)


# ------------------------------------------------------------------
# Scenario comparison
# ------------------------------------------------------------------

def scenario_comparison(dataset_id: str, model_id: str, baseline_index: int,
                        scenarios: list[dict]) -> dict:
    df = _load_dataset(dataset_id)
    model = _load_model_obj(model_id)

    if baseline_index < 0 or baseline_index >= len(df):
        raise ValueError(f"baseline_index {baseline_index} out of range (0-{len(df)-1})")

    target = _get_target_column(dataset_id, model_id)
    feature_cols = [c for c in df.columns if c != target]
    baseline_row = df.iloc[baseline_index].to_dict()
    problem_type = _detect_problem_type(model)

    return DecisionEngine.compare_scenarios(model, baseline_row, scenarios, feature_cols, problem_type)


# ------------------------------------------------------------------
# Recommendations
# ------------------------------------------------------------------

def get_recommendations(dataset_id: str, model_id: str, sample_index: int = 0,
                        business_thresholds: dict | None = None) -> dict:
    df = _load_dataset(dataset_id)
    model = _load_model_obj(model_id)

    if sample_index < 0 or sample_index >= len(df):
        raise ValueError(f"sample_index {sample_index} out of range (0-{len(df)-1})")

    target = _get_target_column(dataset_id, model_id)
    feature_cols = [c for c in df.columns if c != target]
    X = df[feature_cols]
    row = X.iloc[[sample_index]]

    prediction = model.predict(row)[0]
    proba = None
    if hasattr(model, "predict_proba"):
        proba = model.predict_proba(row)[0]

    problem_type = _detect_problem_type(model)

    if problem_type == "classification" and proba is not None:
        risk = DecisionEngine.risk_score(float(max(proba)), uncertainty=1 - float(max(proba)))
    else:
        risk = DecisionEngine.risk_score(0.5)

    estimator, _ = unwrap_pipeline(model)
    feature_importance = []
    if hasattr(estimator, "feature_importances_"):
        importances = estimator.feature_importances_
        for fname, imp in zip(feature_cols, importances):
            feature_importance.append({"feature": fname, "importance": round(float(imp), 6)})
        feature_importance.sort(key=lambda x: x["importance"], reverse=True)

    shap_contributions = None
    try:
        from backend.core.xai_engine import XAIEngine
        if XAIEngine.is_supported(estimator):
            shap_result = XAIEngine.global_explanation(estimator, transform_features(model, X), feature_cols, dataset_id, model_id)
            if shap_result["status"] == "success":
                shap_contributions = shap_result["feature_importance"]
    except Exception:
        pass

    recommendations = RecommendationEngine.generate_from_prediction(
        prediction, risk, feature_importance, shap_contributions, problem_type, business_thresholds
    )

    return {
        "prediction": prediction,
        "confidence": round(float(max(proba)), 4) if proba is not None else None,
        "risk": risk,
        "recommendations": recommendations,
        "top_features": feature_importance[:5],
    }


# ------------------------------------------------------------------
# Decision summary
# ------------------------------------------------------------------

def decision_summary(dataset_id: str, model_id: str, sample_index: int = 0) -> dict:
    df = _load_dataset(dataset_id)
    model = _load_model_obj(model_id)
    model_info = _get_model_info(model_id)

    if sample_index < 0 or sample_index >= len(df):
        raise ValueError(f"sample_index {sample_index} out of range (0-{len(df)-1})")

    target = _get_target_column(dataset_id, model_id)
    feature_cols = [c for c in df.columns if c != target]
    X = df[feature_cols]
    row = X.iloc[[sample_index]]

    prediction = model.predict(row)[0]
    proba = None
    if hasattr(model, "predict_proba"):
        proba = model.predict_proba(row)[0]

    problem_type = _detect_problem_type(model)

    if problem_type == "classification" and proba is not None:
        risk = DecisionEngine.risk_score(float(max(proba)), uncertainty=1 - float(max(proba)))
        pred_result = {
            "prediction": prediction,
            "confidence": round(float(max(proba)), 4),
            "probabilities": [round(float(p), 4) for p in proba],
        }
    else:
        risk = DecisionEngine.risk_score(0.5)
        pred_result = {"prediction": prediction}

    estimator, _ = unwrap_pipeline(model)
    feature_importance = []
    if hasattr(estimator, "feature_importances_"):
        importances = estimator.feature_importances_
        for fname, imp in zip(feature_cols, importances):
            feature_importance.append({"feature": fname, "importance": round(float(imp), 6)})
        feature_importance.sort(key=lambda x: x["importance"], reverse=True)

    shap_contributions = None
    try:
        from backend.core.xai_engine import XAIEngine
        if XAIEngine.is_supported(estimator):
            shap_result = XAIEngine.global_explanation(estimator, transform_features(model, X), feature_cols, dataset_id, model_id)
            if shap_result["status"] == "success":
                shap_contributions = shap_result["feature_importance"]
    except Exception:
        pass

    recommendations = RecommendationEngine.generate_from_prediction(
        pred_result, risk, feature_importance, shap_contributions, problem_type
    )

    return DecisionEngine.decision_summary(
        prediction_result=pred_result,
        risk_result=risk,
        recommendations=recommendations,
        model_info=model_info,
        top_drivers=feature_importance[:5],
    )


# ------------------------------------------------------------------
# Helpers
# ------------------------------------------------------------------

def _detect_problem_type(model) -> str:
    name = type(model).__name__
    if "Classifier" in name or "NB" in name:
        return "classification"
    if "Regressor" in name:
        return "regression"
    if hasattr(model, "predict_proba"):
        return "classification"
    return "regression"
