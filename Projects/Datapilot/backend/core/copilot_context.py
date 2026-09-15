"""
Copilot Context — Builds context sections from DataPilot state.

Combines dataset, EDA, ML, XAI, and Decision Intelligence context
into a compact representation for the Copilot prompt.
"""

from backend.stores import datasets, trained_models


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

    return "\n".join(lines)


def build_model_context(dataset_id: str = None) -> str:
    lines = []
    if trained_models:
        lines.append(f"Trained models in memory: {len(trained_models)}")
        for mid in list(trained_models.keys())[:5]:
            model = trained_models[mid]
            lines.append(f"  Model ID: {mid}, Type: {type(model).__name__}")
    else:
        lines.append("No trained models in memory")
    return "\n".join(lines)


def build_xai_context(model_id: str) -> str:
    import json
    import os
    shap_path = os.path.join("storage", "shap", f"{model_id}_global.json")
    if os.path.exists(shap_path):
        try:
            with open(shap_path) as f:
                data = json.load(f)
            lines = ["XAI (SHAP) Feature Importance:"]
            for item in data[:5]:
                lines.append(f"  {item['feature']}: {item['shap_importance']:.4f}")
            return "\n".join(lines)
        except Exception:
            pass
    return ""


def build_decision_context(model_id: str) -> str:
    lines = []
    if model_id in trained_models:
        model = trained_models[model_id]
        name = type(model).__name__
        lines.append(f"Model: {name}")
        if hasattr(model, "n_features_in_"):
            lines.append(f"Features: {model.n_features_in_}")
        if hasattr(model, "n_classes_"):
            lines.append(f"Classes: {model.n_classes_}")
    return "\n".join(lines)


def build_full_context(dataset_id: str = None, model_id: str = None) -> str:
    sections = []
    if dataset_id:
        ds_ctx = build_dataset_context(dataset_id)
        if ds_ctx:
            sections.append(ds_ctx)
        eda_ctx = build_eda_context(dataset_id)
        if eda_ctx:
            sections.append(eda_ctx)

    model_ctx = build_model_context(dataset_id)
    if model_ctx:
        sections.append(model_ctx)

    if model_id:
        xai_ctx = build_xai_context(model_id)
        if xai_ctx:
            sections.append(xai_ctx)
        dec_ctx = build_decision_context(model_id)
        if dec_ctx:
            sections.append(dec_ctx)

    return "\n\n".join(sections)
