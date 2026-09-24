"""
Copilot Context — Builds concise, structured context sections from DataPilot state.

Separate builders per context source:
    build_dataset_context  → DATASET context (rows/columns/missing)
    build_eda_context      → DATASET/EDA stats (bounded)
    build_model_context    → MODEL context (active model + experiment history)
    build_xai_context      → XAI context (SHAP global importance)
    build_decision_context → DECISION context (status + what's needed)

All sections are deliberately short — never dump whole datasets/documents.
"""

import json
import logging
import os

from backend.stores import datasets, trained_models

logger = logging.getLogger(__name__)


def dataset_available(dataset_id: str) -> bool:
    return bool(dataset_id) and dataset_id in datasets


def build_dataset_context(dataset_id: str) -> str:
    if dataset_id not in datasets:
        return ""
    ds = datasets[dataset_id]
    df = ds["df"]
    lines = [
        f"Dataset: {ds.get('name', 'unknown')}",
        f"Rows: {len(df)}, Columns: {len(df.columns)}",
        f"Column names: {', '.join(df.columns.tolist()[:20])}",
    ]
    dtypes = df.dtypes.value_counts()
    dtype_str = ", ".join(f"{k}: {v}" for k, v in dtypes.items())
    lines.append(f"Data types: {dtype_str}")

    missing = df.isnull().sum()
    missing_cols = missing[missing > 0]
    if len(missing_cols) > 0:
        lines.append(f"Columns with missing values: {', '.join(f'{c} ({v})' for c, v in missing_cols.head(10).items())}")
    else:
        lines.append("No missing values")

    return "\n".join(lines)


def build_eda_context(dataset_id: str) -> str:
    if dataset_id not in datasets:
        return ""
    df = datasets[dataset_id]["df"]
    lines = ["EDA Summary:"]

    numeric = df.select_dtypes(include=["number"])
    if len(numeric.columns) > 0:
        stats = numeric.describe().round(2)
        lines.append("Numeric columns summary:")
        for col in numeric.columns[:5]:
            s = stats[col]
            lines.append(f"  {col}: mean={s.get('mean', 'N/A')}, std={s.get('std', 'N/A')}, min={s.get('min', 'N/A')}, max={s.get('max', 'N/A')}")

    corr = numeric.corr()
    high_corr = []
    for i in range(len(corr.columns)):
        for j in range(i + 1, len(corr.columns)):
            if abs(corr.iloc[i, j]) > 0.7:
                high_corr.append((corr.columns[i], corr.columns[j], round(corr.iloc[i, j], 2)))
    if high_corr:
        lines.append("Highly correlated features (>0.7):")
        for f1, f2, val in high_corr[:5]:
            lines.append(f"  {f1} <-> {f2}: {val}")

    categorical = df.select_dtypes(include=["object", "category"])
    if len(categorical.columns) > 0:
        lines.append("Categorical columns:")
        for col in categorical.columns[:5]:
            lines.append(f"  {col}: {df[col].nunique()} unique values")

    return "\n".join(lines)


def build_model_context(dataset_id: str = None, model_id: str = None, experiments: list[dict] | None = None) -> str:
    """Active model + experiment history (bounded to the 6 most recent)."""
    lines = []

    if model_id:
        if model_id in trained_models:
            lines.append(f"Active model: {model_id} ({type(trained_models[model_id]).__name__})")
        else:
            lines.append(f"Active model: {model_id} (not currently loaded in memory)")

    if experiments:
        lines.append("Experiment history (most recent first):")
        for exp in experiments[:6]:
            m = exp.get("metrics") or {}
            prob = exp.get("problem_type", "?")
            key = "accuracy" if prob == "classification" else "r2"
            base = f"- {exp.get('model_type', '?')} ({prob}) on {exp.get('dataset_name', '?')}: {key}={m.get(key, 'n/a')}"
            if prob == "classification" and m.get("f1") is not None:
                base += f", f1={m['f1']}"
            elif prob != "classification" and m.get("rmse") is not None:
                base += f", rmse={m['rmse']}"
            tgt = exp.get("target_column") or ""
            if tgt:
                base += f", target={tgt}"
            lines.append(base)

    if not experiments and not model_id:
        if trained_models:
            lines.append(f"Trained models in memory: {len(trained_models)}")
            for mid in list(trained_models.keys())[:5]:
                lines.append(f"  Model ID: {mid}, Type: {type(trained_models[mid]).__name__}")
        else:
            lines.append("No trained models in memory")
    elif trained_models:
        lines.append(f"Models loaded in memory: {len(trained_models)}")

    return "\n".join(lines)


def build_selection_context(dataset_id: str, experiments: list[dict] | None = None) -> str:
    """Dataset-aware model-selection context. States the problem type ONLY when
    an experiment on this dataset provides it — never invents it."""
    if not dataset_id or dataset_id not in datasets:
        return ""
    name = datasets[dataset_id].get("name", "unknown")
    lines = [f"Model selection request for dataset: {name}"]
    exp = next(
        (e for e in (experiments or []) if e.get("dataset_name") == name), None
    )
    if exp:
        tgt = exp.get("target_column") or "unknown"
        lines.append(
            f"Problem type (detected from an experiment on this dataset): "
            f"{exp.get('problem_type', 'unknown')} (target: {tgt})"
        )
    else:
        lines.append(
            "Problem type: not yet determined for this dataset (no experiment "
            "has been run on it). Do not invent it — suggest general candidates "
            "and ask the user to select a target column so DataPilot can "
            "compare models on their actual data."
        )
    if trained_models:
        lines.append(f"Models available in memory: {len(trained_models)}")
    return "\n".join(lines)


def build_xai_context(model_id: str) -> str:
    if not model_id:
        return ""
    shap_path = os.path.join("storage", "shap", f"{model_id}_global.json")
    if os.path.exists(shap_path):
        try:
            with open(shap_path) as f:
                data = json.load(f)
            items = data.get("feature_importance", data) if isinstance(data, dict) else data
            lines = [
                "Model explanation (mean absolute SHAP contribution — "
                "higher means stronger influence on the prediction):"
            ]
            for item in items[:5]:
                lines.append(f"  {item.get('feature')}: {float(item.get('shap_importance', 0)):.4f}")
            return "\n".join(lines)
        except Exception as e:
            logger.warning("Failed to read SHAP artifact for %s: %s", model_id, e)
    return ""


def build_decision_context(model_id: str = None, experiments: list[dict] | None = None) -> str:
    """Decision intelligence status — honest about what has (not) been run."""
    lines = ["Decision intelligence status:"]
    lines.append("- Prediction / risk / recommendation results: not available yet (nothing has been run in this session).")

    if experiments:
        best = None
        best_val = -1e18
        for exp in experiments:
            m = exp.get("metrics") or {}
            key = "accuracy" if exp.get("problem_type") == "classification" else "r2"
            try:
                val = float(m.get(key, -1e18))
            except (TypeError, ValueError):
                val = -1e18
            if val > best_val:
                best_val, best = val, exp
        if best is not None:
            m = best.get("metrics") or {}
            key = "accuracy" if best.get("problem_type") == "classification" else "r2"
            lines.append(
                f"- Best experiment so far: {best.get('model_type')} "
                f"({best.get('problem_type')}), {key}={m.get(key, 'n/a')}"
            )
        lines.append("- To get per-record risk levels and recommendations, run a prediction / decision analysis on your dataset.")
    else:
        lines.append("- Train a model first; then run a prediction / decision analysis to get risk levels and recommendations.")

    return "\n".join(lines)


def build_full_context(dataset_id: str = None, model_id: str = None, experiments: list[dict] | None = None) -> str:
    """All context sources concatenated (kept for backward compatibility)."""
    sections = []
    if dataset_id:
        ds = build_dataset_context(dataset_id)
        if ds:
            sections.append(ds)
        eda = build_eda_context(dataset_id)
        if eda:
            sections.append(eda)

    model_ctx = build_model_context(dataset_id, model_id=model_id, experiments=experiments)
    if model_ctx:
        sections.append(model_ctx)

    if model_id:
        xai = build_xai_context(model_id)
        if xai:
            sections.append(xai)
        sections.append(build_decision_context(model_id=model_id, experiments=experiments))
    elif experiments:
        sections.append(build_decision_context(experiments=experiments))

    return "\n\n".join(sections)
