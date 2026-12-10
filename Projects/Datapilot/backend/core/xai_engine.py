"""
XAI Engine — Explainable AI using SHAP.

Provides global and local explanations with graceful fallback
for unsupported model types.
"""

import os
import json
import numpy as np
import pandas as pd

try:
    import shap
    HAS_SHAP = True
except ImportError:
    HAS_SHAP = False

SHAP_DIR = os.path.join("storage", "shap")


def _ensure_shap_dir():
    os.makedirs(SHAP_DIR, exist_ok=True)


class XAIEngine:

    SUPPORTED_GLOBAL = {
        "DecisionTreeClassifier", "DecisionTreeRegressor",
        "RandomForestClassifier", "RandomForestRegressor",
        "GradientBoostingClassifier", "GradientBoostingRegressor",
        "AdaBoostClassifier", "AdaBoostRegressor",
    }
    SUPPORTED_LOCAL = {
        "LogisticRegression", "LinearRegression", "Ridge", "Lasso",
    }
    TREE_MODELS = {
        "DecisionTreeClassifier", "DecisionTreeRegressor",
        "RandomForestClassifier", "RandomForestRegressor",
        "GradientBoostingClassifier", "GradientBoostingRegressor",
        "AdaBoostClassifier", "AdaBoostRegressor",
    }
    LINEAR_MODELS = {"LogisticRegression", "LinearRegression", "Ridge", "Lasso"}
    SVM_MODELS = {"SVC", "SVR"}
    KNN_MODELS = {"KNeighborsClassifier", "KNeighborsRegressor"}
    NAIVE_BAYES_MODELS = {"GaussianNB"}

    @staticmethod
    def is_supported(model) -> bool:
        if not HAS_SHAP:
            return False
        name = type(model).__name__
        return name in (XAIEngine.TREE_MODELS | XAIEngine.LINEAR_MODELS | XAIEngine.SVM_MODELS | XAIEngine.KNN_MODELS | XAIEngine.NAIVE_BAYES_MODELS)

    @staticmethod
    def _get_explainer(model, X):
        name = type(model).__name__
        if name in XAIEngine.TREE_MODELS:
            return shap.TreeExplainer(model)
        if name in XAIEngine.LINEAR_MODELS:
            return shap.LinearExplainer(model, X)
        if name in XAIEngine.SVM_MODELS:
            return shap.KernelExplainer(model.predict, shap.sample(X, min(100, len(X))))
        if name in XAIEngine.KNN_MODELS:
            return shap.KernelExplainer(model.predict, shap.sample(X, min(100, len(X))))
        if name in XAIEngine.NAIVE_BAYES_MODELS:
            return shap.KernelExplainer(model.predict_proba if hasattr(model, "predict_proba") else model.predict, shap.sample(X, min(100, len(X))))
        raise ValueError(f"Unsupported model type: {name}")

    @staticmethod
    def global_explanation(model, X: pd.DataFrame, feature_names: list[str], dataset_id: str, model_id: str) -> dict:
        if not HAS_SHAP:
            return {"status": "unavailable", "reason": "SHAP not installed"}
        if not XAIEngine.is_supported(model):
            return {"status": "unsupported", "reason": f"Model type '{type(model).__name__}' is not supported for SHAP explanations"}

        try:
            explainer = XAIEngine._get_explainer(model, X.values)
            shap_values = explainer.shap_values(X.values)

            if isinstance(shap_values, list):
                mean_abs = np.mean([np.abs(sv) for sv in shap_values], axis=0)
            elif shap_values.ndim == 3:
                mean_abs = np.abs(shap_values).mean(axis=(0, 2))
            else:
                mean_abs = np.abs(shap_values).mean(axis=0)

            importance = []
            for name, val in zip(feature_names, mean_abs):
                importance.append({"feature": name, "shap_importance": round(float(val), 6)})
            importance.sort(key=lambda x: x["shap_importance"], reverse=True)

            _ensure_shap_dir()
            artifact_path = os.path.join(SHAP_DIR, f"{model_id}_global.json")
            with open(artifact_path, "w") as f:
                json.dump(importance, f, indent=2)

            return {
                "status": "success",
                "model_type": type(model).__name__,
                "n_features": len(feature_names),
                "feature_importance": importance,
                "artifact_path": artifact_path,
            }
        except Exception as e:
            return {"status": "error", "reason": str(e)}

    @staticmethod
    def local_explanation(model, X: pd.DataFrame, sample_index: int, feature_names: list[str],
                          model_id: str, dataset_id: str, target_names: list[str] | None = None,
                          display_df: pd.DataFrame | None = None) -> dict:
        if not HAS_SHAP:
            return {"status": "unavailable", "reason": "SHAP not installed"}
        if not XAIEngine.is_supported(model):
            return {"status": "unsupported", "reason": f"Model type '{type(model).__name__}' is not supported for SHAP explanations"}
        if sample_index < 0 or sample_index >= len(X):
            return {"status": "error", "reason": f"sample_index {sample_index} out of range (0-{len(X)-1})"}

        try:
            explainer = XAIEngine._get_explainer(model, X.values)
            sample = X.iloc[[sample_index]].values
            shap_values = explainer.shap_values(sample)

            if isinstance(shap_values, list):
                sv = np.array([v[0] for v in shap_values])
            elif shap_values.ndim == 3:
                sv = shap_values[0].mean(axis=1)
            else:
                sv = shap_values[0]

            display = display_df if display_df is not None else X
            contributions = []
            for name, val in zip(feature_names, sv):
                contributions.append({
                    "feature": name,
                    "value": round(float(display.iloc[sample_index][name]), 6) if pd.api.types.is_numeric_dtype(display[name]) else str(display.iloc[sample_index][name]),
                    "shap_value": round(float(val), 6),
                    "direction": "positive" if val > 0 else "negative",
                })
            contributions.sort(key=lambda x: abs(x["shap_value"]), reverse=True)

            predicted = model.predict(sample)[0]
            predicted_proba = None
            if hasattr(model, "predict_proba"):
                predicted_proba = model.predict_proba(sample)[0].tolist()
                predicted_proba = [round(float(p), 4) for p in predicted_proba]

            if target_names and isinstance(predicted, (int, np.integer)):
                predicted = target_names[predicted]

            _ensure_shap_dir()
            artifact_path = os.path.join(SHAP_DIR, f"{model_id}_local_{sample_index}.json")
            with open(artifact_path, "w") as f:
                json.dump(contributions, f, indent=2)

            return {
                "status": "success",
                "sample_index": sample_index,
                "predicted_value": predicted,
                "predicted_proba": predicted_proba,
                "contributions": contributions,
                "artifact_path": artifact_path,
            }
        except Exception as e:
            return {"status": "error", "reason": str(e)}
