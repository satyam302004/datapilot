"""
Evaluation Engine — Unified model evaluation for AutoML and Model Arena.

Provides a single source of truth for metric calculations.
"""

import numpy as np
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    confusion_matrix, classification_report, roc_auc_score,
    mean_squared_error, mean_absolute_error, r2_score,
)


class EvaluationEngine:

    CLASSIFICATION_METRICS = ["accuracy", "precision", "recall", "f1", "auc_roc"]
    REGRESSION_METRICS = ["mae", "mse", "rmse", "r2"]

    # --- Classification ---------------------------------------------------

    @staticmethod
    def classification_metrics(y_true, y_pred, y_proba=None) -> dict:
        avg = "weighted" if len(np.unique(y_true)) > 2 else "binary"
        metrics = {
            "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
            "precision": round(float(precision_score(y_true, y_pred, average=avg, zero_division=0)), 4),
            "recall": round(float(recall_score(y_true, y_pred, average=avg, zero_division=0)), 4),
            "f1": round(float(f1_score(y_true, y_pred, average=avg, zero_division=0)), 4),
        }

        if y_proba is not None:
            try:
                if y_proba.shape[1] == 2:
                    metrics["auc_roc"] = round(float(roc_auc_score(y_true, y_proba[:, 1])), 4)
                else:
                    metrics["auc_roc"] = round(float(
                        roc_auc_score(y_true, y_proba, multi_class="ovr", average="weighted")
                    ), 4)
            except Exception:
                metrics["auc_roc"] = None
        else:
            metrics["auc_roc"] = None

        return metrics

    @staticmethod
    def confusion_matrix(y_true, y_pred) -> list:
        return confusion_matrix(y_true, y_pred).tolist()

    @staticmethod
    def classification_report(y_true, y_pred, target_names=None) -> dict | None:
        try:
            cr = classification_report(y_true, y_pred, target_names=target_names, output_dict=True)
            clean = {}
            for k, v in cr.items():
                if isinstance(v, dict):
                    clean[k] = {kk: round(float(vv), 4) for kk, vv in v.items()}
                else:
                    clean[k] = round(float(v), 4)
            return clean
        except Exception:
            return None

    # --- Regression -------------------------------------------------------

    @staticmethod
    def regression_metrics(y_true, y_pred) -> dict:
        return {
            "mae": round(float(mean_absolute_error(y_true, y_pred)), 4),
            "mse": round(float(mean_squared_error(y_true, y_pred)), 4),
            "rmse": round(float(np.sqrt(mean_squared_error(y_true, y_pred))), 4),
            "r2": round(float(r2_score(y_true, y_pred)), 4),
        }

    # --- Primary metric selection -----------------------------------------

    @staticmethod
    def primary_metric_for(problem_type: str, metric_name: str | None = None) -> str:
        defaults = {"classification": "accuracy", "regression": "r2"}
        if metric_name:
            valid = (EvaluationEngine.CLASSIFICATION_METRICS
                     if problem_type == "classification"
                     else EvaluationEngine.REGRESSION_METRICS)
            if metric_name in valid:
                return metric_name
        return defaults.get(problem_type, "accuracy")

    @staticmethod
    def score_from_metrics(metrics: dict, primary: str) -> float:
        return float(metrics.get(primary, 0))

    # --- Ranking ----------------------------------------------------------

    @staticmethod
    def rank_models(results: list[dict], problem_type: str, primary_metric: str | None = None) -> list[dict]:
        primary = EvaluationEngine.primary_metric_for(problem_type, primary_metric)
        scored = []
        for r in results:
            if r.get("error"):
                scored.append({**r, "_rank_score": -1})
                continue
            m = r.get("metrics", {})
            scored.append({**r, "_rank_score": EvaluationEngine.score_from_metrics(m, primary)})

        scored.sort(key=lambda x: x["_rank_score"], reverse=True)
        for i, r in enumerate(scored, 1):
            r["rank"] = i
        return scored

    # --- Feature importance extraction ------------------------------------

    @staticmethod
    def feature_importance(model, feature_names: list[str]) -> list[dict]:
        importance = []
        try:
            if hasattr(model, "feature_importances_"):
                importances = model.feature_importances_
            elif hasattr(model, "coef_"):
                importances = np.abs(model.coef_).flatten()
                if len(importances) != len(feature_names):
                    return []
            else:
                return []
            for name, imp in zip(feature_names, importances):
                importance.append({"feature": name, "importance": round(float(imp), 6)})
            importance.sort(key=lambda x: x["importance"], reverse=True)
        except Exception:
            pass
        return importance
