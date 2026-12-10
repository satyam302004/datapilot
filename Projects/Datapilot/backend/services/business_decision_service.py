"""
Business Decision Service — Aggregates all intelligence into structured business decisions.

Consumes existing services: quality, profiling, EDA, experiments, XAI, decision intelligence.
"""

import numpy as np
import pandas as pd
from backend.stores import datasets, trained_models
from backend.core.quality import assess_quality
from backend.core.decision_engine import DecisionEngine
from backend.core.recommendation_engine import RecommendationEngine
from backend.core.model_pipeline import unwrap_pipeline
from backend.services import experiment_service, profiling_service, eda_service


def _safe_quality(df):
    try:
        return assess_quality(df)
    except Exception:
        return {"health_score": 0, "issues": []}


def _safe_profile(df):
    try:
        return profiling_service.profile_dataset(df)
    except Exception:
        return {"overview": {}, "columns": []}


def _get_target_column(dataset_id: str, model_id: str = None) -> str | None:
    """Resolve the target column for a dataset."""
    ds = datasets.get(dataset_id, {})
    target = ds.get("target_column")
    if target:
        return target
    df = datasets[dataset_id]["df"]
    if "target" in df.columns:
        return "target"
    return df.columns[-1]


def _safe_eda(df):
    try:
        return eda_service.run_eda(df)
    except Exception:
        return {}


def _get_model_info(model_id: str, db=None) -> dict:
    if db:
        exp = experiment_service.get_experiment(db, model_id)
        if exp:
            return {
                "model_name": exp.get("model_type", "Unknown"),
                "model_type": exp.get("model_type", "Unknown"),
                "problem_type": exp.get("problem_type", "classification"),
                "target_column": exp.get("target_column", ""),
                "metrics": exp.get("metrics", {}),
                "feature_columns": exp.get("feature_columns", []),
            }
    if model_id in trained_models:
        model = trained_models[model_id]
        name = type(model).__name__
        problem = "classification" if "Classifier" in name or hasattr(model, "predict_proba") else "regression"
        return {"model_name": name, "model_type": name, "problem_type": problem, "metrics": {}}
    return {}


def _detect_problem_type(model) -> str:
    name = type(model).__name__
    if "Classifier" in name or "NB" in name:
        return "classification"
    if "Regressor" in name:
        return "regression"
    if hasattr(model, "predict_proba"):
        return "classification"
    return "regression"


# ------------------------------------------------------------------
# Business Decision Status
# ------------------------------------------------------------------

def determine_decision_status(quality_score: int, model_metrics: dict,
                              risk_counts: dict, high_risk_pct: float) -> str:
    if quality_score < 40:
        return "INSUFFICIENT_DATA"

    primary_metric = 0
    for key in ["accuracy", "r2", "f1"]:
        if key in model_metrics:
            primary_metric = model_metrics[key]
            break

    if primary_metric < 0.5 and quality_score < 60:
        return "INSUFFICIENT_DATA"

    if high_risk_pct > 0.3 or primary_metric < 0.6:
        return "CRITICAL"
    if high_risk_pct > 0.15 or primary_metric < 0.75:
        return "ATTENTION_REQUIRED"
    if high_risk_pct > 0.05 or primary_metric < 0.85:
        return "CAUTION"
    return "POSITIVE"


def _decision_rationale(status: str, quality_score: int, model_metrics: dict,
                        risk_counts: dict, high_risk_pct: float) -> str:
    parts = []
    parts.append(f"Data quality score: {quality_score}/100")

    primary = 0
    metric_name = "N/A"
    for key in ["accuracy", "r2", "f1"]:
        if key in model_metrics:
            primary = model_metrics[key]
            metric_name = key
            break
    parts.append(f"Model {metric_name}: {primary:.1%}" if isinstance(primary, float) else f"Model {metric_name}: {primary}")

    total = sum(risk_counts.values()) or 1
    high_pct = risk_counts.get("HIGH", 0) + risk_counts.get("CRITICAL", 0)
    parts.append(f"High/Critical risk: {high_pct}/{total} ({high_pct/total:.0%})")

    status_messages = {
        "POSITIVE": "Results are satisfactory. Proceed with confidence.",
        "CAUTION": "Minor concerns detected. Monitor key areas.",
        "ATTENTION_REQUIRED": "Issues detected. Review before proceeding.",
        "CRITICAL": "Significant problems found. Immediate review recommended.",
        "INSUFFICIENT_DATA": "Insufficient data quality or model performance for reliable decisions.",
    }
    parts.append(status_messages.get(status, "Unknown status."))

    return ". ".join(parts) + "."


# ------------------------------------------------------------------
# Aggregate intelligence
# ------------------------------------------------------------------

def get_overview(dataset_id: str, db=None) -> dict:
    if dataset_id not in datasets:
        raise ValueError(f"Dataset '{dataset_id}' not found")
    ds = datasets[dataset_id]
    df = ds["df"]
    quality = _safe_quality(df)
    experiments = experiment_service.list_experiments(db) if db else []

    best_metric = None
    for exp in experiments:
        m = exp.get("metrics", {})
        for key in ["accuracy", "r2", "f1"]:
            if key in m:
                val = m[key]
                if best_metric is None or val > best_metric:
                    best_metric = val

    return {
        "dataset_name": ds.get("name", "unknown"),
        "rows": len(df),
        "columns": len(df.columns),
        "quality_score": quality.get("health_score", 0),
        "total_experiments": len(experiments),
        "models_trained": len(trained_models),
        "best_metric": round(best_metric, 4) if best_metric else None,
    }


def get_data_health(dataset_id: str) -> dict:
    if dataset_id not in datasets:
        raise ValueError(f"Dataset '{dataset_id}' not found")
    df = datasets[dataset_id]["df"]
    quality = _safe_quality(df)
    profile = _safe_profile(df)

    return {
        "health_score": quality.get("health_score", 0),
        "missing": quality.get("missing", {}),
        "duplicates": quality.get("duplicates", {}),
        "outliers": quality.get("outliers", {}),
        "constant_columns": quality.get("constant_columns", []),
        "issues": quality.get("issues", []),
        "column_count": len(df.columns),
        "row_count": len(df),
    }


def get_model_performance(dataset_id: str, db=None) -> dict:
    experiments = experiment_service.list_experiments(db) if db else []
    ds_exps = [e for e in experiments if e.get("dataset_name") == datasets.get(dataset_id, {}).get("name")]

    if not ds_exps:
        return {"experiments": [], "best": None, "total": 0}

    best = None
    for exp in ds_exps:
        m = exp.get("metrics", {})
        for key in ["accuracy", "r2", "f1"]:
            if key in m:
                val = m[key]
                if best is None or val > best.get("value", 0):
                    best = {"model": exp.get("model_type"), "metric": key, "value": val, "experiment_id": exp.get("id")}

    return {
        "experiments": ds_exps[:10],
        "best": best,
        "total": len(ds_exps),
    }


def get_prediction_insights(dataset_id: str, model_id: str) -> dict:
    if dataset_id not in datasets:
        raise ValueError(f"Dataset '{dataset_id}' not found")
    if model_id not in trained_models:
        return {"status": "no_model"}

    df = datasets[dataset_id]["df"]
    model = trained_models[model_id]
    target = _get_target_column(dataset_id)
    feature_cols = [c for c in df.columns if c != target]
    X = df[feature_cols]

    predictions = model.predict(X)
    problem_type = _detect_problem_type(model)

    if problem_type == "classification":
        unique, counts = np.unique(predictions, return_counts=True)
        dist = {str(k): int(v) for k, v in zip(unique, counts)}
        return {"problem_type": "classification", "distribution": dist, "total": len(predictions)}
    else:
        preds = np.array(predictions, dtype=float)
        return {
            "problem_type": "regression",
            "mean": round(float(preds.mean()), 4),
            "std": round(float(preds.std()), 4),
            "min": round(float(preds.min()), 4),
            "max": round(float(preds.max()), 4),
            "total": len(predictions),
        }


def get_risk_summary(dataset_id: str, model_id: str, sample_count: int = 50) -> dict:
    if dataset_id not in datasets or model_id not in trained_models:
        return {"counts": {"LOW": 0, "MEDIUM": 0, "HIGH": 0, "CRITICAL": 0}, "total": 0}

    df = datasets[dataset_id]["df"]
    model = trained_models[model_id]
    target = _get_target_column(dataset_id)
    feature_cols = [c for c in df.columns if c != target]
    X = df[feature_cols]

    n = min(sample_count, len(X))
    predictions = model.predict(X.iloc[:n])
    problem_type = _detect_problem_type(model)

    counts = {"LOW": 0, "MEDIUM": 0, "HIGH": 0, "CRITICAL": 0}

    if problem_type == "classification" and hasattr(model, "predict_proba"):
        probas = model.predict_proba(X.iloc[:n])
        for proba in probas:
            max_prob = float(max(proba))
            risk = DecisionEngine.risk_score(max_prob, uncertainty=1 - max_prob)
            counts[risk["level"]] = counts.get(risk["level"], 0) + 1
    else:
        for _ in range(n):
            risk = DecisionEngine.risk_score(0.5)
            counts[risk["level"]] = counts.get(risk["level"], 0) + 1

    return {"counts": counts, "total": n, "high_risk_pct": round((counts["HIGH"] + counts["CRITICAL"]) / max(n, 1), 4)}


def get_top_drivers(dataset_id: str, model_id: str) -> list:
    if model_id not in trained_models:
        return []

    model = trained_models[model_id]
    estimator, _ = unwrap_pipeline(model)
    feature_importance = []

    if hasattr(estimator, "feature_importances_"):
        importances = estimator.feature_importances_
        df = datasets.get(dataset_id, {}).get("df")
        if df is not None:
            target = _get_target_column(dataset_id)
            feature_cols = [c for c in df.columns if c != target]
            for fname, imp in zip(feature_cols, importances):
                feature_importance.append({"feature": fname, "importance": round(float(imp), 6)})
            feature_importance.sort(key=lambda x: x["importance"], reverse=True)

    return feature_importance[:10]


def get_recommendations_summary(dataset_id: str, model_id: str) -> list:
    if dataset_id not in datasets or model_id not in trained_models:
        return []

    df = datasets[dataset_id]["df"]
    model = trained_models[model_id]
    target = _get_target_column(dataset_id)
    feature_cols = [c for c in df.columns if c != target]
    X = df[feature_cols]
    row = X.iloc[[0]]

    prediction = model.predict(row)[0]
    proba = None
    if hasattr(model, "predict_proba"):
        proba = model.predict_proba(row)[0]

    problem_type = _detect_problem_type(model)
    if problem_type == "classification" and proba is not None:
        risk = DecisionEngine.risk_score(float(max(proba)), uncertainty=1 - float(max(proba)))
    else:
        risk = DecisionEngine.risk_score(0.5)

    importance = get_top_drivers(dataset_id, model_id)
    return RecommendationEngine.generate_from_prediction(
        prediction, risk, importance, problem_type=problem_type
    )


# ------------------------------------------------------------------
# Full business decision
# ------------------------------------------------------------------

def get_business_decision(dataset_id: str, model_id: str = None, db=None) -> dict:
    overview = get_overview(dataset_id, db)
    data_health = get_data_health(dataset_id)

    model_performance = get_model_performance(dataset_id, db)
    prediction_insights = {}
    risk_summary = {"counts": {"LOW": 0, "MEDIUM": 0, "HIGH": 0, "CRITICAL": 0}, "total": 0}
    top_drivers = []
    recommendations = []

    if model_id:
        prediction_insights = get_prediction_insights(dataset_id, model_id)
        risk_summary = get_risk_summary(dataset_id, model_id)
        top_drivers = get_top_drivers(dataset_id, model_id)
        recommendations = get_recommendations_summary(dataset_id, model_id)

    best_metric = overview.get("best_metric") or 0
    high_risk_pct = risk_summary.get("high_risk_pct", 0)
    status = determine_decision_status(overview["quality_score"], {"accuracy": best_metric}, risk_summary["counts"], high_risk_pct)
    rationale = _decision_rationale(status, overview["quality_score"], {"accuracy": best_metric}, risk_summary["counts"], high_risk_pct)

    return {
        "overview": overview,
        "data_health": data_health,
        "model_performance": model_performance,
        "prediction_insights": prediction_insights,
        "risk_summary": risk_summary,
        "top_drivers": top_drivers,
        "recommendations": recommendations,
        "decision": {
            "status": status,
            "rationale": rationale,
            "evidence": {
                "quality_score": overview["quality_score"],
                "best_metric": best_metric,
                "high_risk_pct": high_risk_pct,
                "top_driver": top_drivers[0]["feature"] if top_drivers else None,
            },
        },
    }


# ------------------------------------------------------------------
# Executive summary
# ------------------------------------------------------------------

def get_executive_summary(dataset_id: str, model_id: str = None, db=None) -> dict:
    decision = get_business_decision(dataset_id, model_id, db)
    overview = decision["overview"]
    health = decision["data_health"]
    model_perf = decision["model_performance"]
    risk = decision["risk_summary"]
    status = decision["decision"]["status"]
    recs = decision["recommendations"]
    drivers = decision["top_drivers"]

    status_emojis = {
        "POSITIVE": "POSITIVE",
        "CAUTION": "CAUTION",
        "ATTENTION_REQUIRED": "ATTENTION REQUIRED",
        "CRITICAL": "CRITICAL",
        "INSUFFICIENT_DATA": "INSUFFICIENT DATA",
    }

    headline = f"Dataset '{overview['dataset_name']}' — {status_emojis.get(status, status)}"

    findings = []
    findings.append(f"Dataset contains {overview['rows']} rows and {overview['columns']} columns")
    findings.append(f"Data quality score: {overview['quality_score']}/100")

    if model_perf.get("best"):
        best = model_perf["best"]
        findings.append(f"Best model: {best['model']} ({best['metric']}: {best['value']:.4f})")
    elif model_perf.get("total", 0) == 0:
        findings.append("No models trained yet")

    if risk.get("total", 0) > 0:
        high = risk["counts"].get("HIGH", 0) + risk["counts"].get("CRITICAL", 0)
        findings.append(f"Risk distribution: {risk['counts'].get('LOW', 0)} low, {risk['counts'].get('MEDIUM', 0)} medium, {high} high/critical")

    if drivers:
        findings.append(f"Top driver: {drivers[0]['feature']} (importance: {drivers[0]['importance']:.4f})")

    risks = []
    for issue in health.get("issues", []):
        if issue.get("severity") in ("critical", "high"):
            risks.append(issue.get("message", "Unknown issue"))
    if risk.get("high_risk_pct", 0) > 0.1:
        risks.append(f"High risk prediction rate: {risk['high_risk_pct']:.0%}")

    actions = [r.get("recommendation", "") for r in recs if r.get("priority") == "HIGH"][:5]
    if not actions:
        actions = [r.get("recommendation", "") for r in recs][:3]

    return {
        "headline": headline,
        "summary": f"Analysis of '{overview['dataset_name']}' with {overview['rows']} rows. Quality score {overview['quality_score']}/100. Status: {status}.",
        "key_findings": findings,
        "risks": risks,
        "recommended_actions": actions,
        "decision_status": status,
    }
