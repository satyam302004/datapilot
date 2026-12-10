"""
AutoML Engine — Automatic problem detection, model selection, and ranking.

Reuses the existing MLEngine for training and the new EvaluationEngine
for metric calculations.
"""

import time
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.preprocessing import LabelEncoder, StandardScaler

from backend.core.ml_engine import MLEngine
from backend.core.evaluation_engine import EvaluationEngine


class AutoMLEngine:

    CLASSIFICATION_THRESHOLD_UNIQUE = 20
    MIN_ROWS_FOR_TRAINING = 10

    def __init__(self):
        self.ml_engine = MLEngine()

    # ------------------------------------------------------------------
    # Problem detection
    # ------------------------------------------------------------------

    def detect_problem(self, df: pd.DataFrame, target_column: str | None = None,
                       user_problem_type: str | None = None) -> dict:
        if target_column and target_column not in df.columns:
            raise ValueError(f"Target column '{target_column}' not found in dataset")

        if user_problem_type in ("classification", "regression"):
            if target_column:
                return {"problem_type": user_problem_type, "target": target_column, "auto_detected": False}
            detected_target = self._detect_target(df, user_problem_type)
            return {"problem_type": user_problem_type, "target": detected_target, "auto_detected": True}

        if not target_column:
            detected_target = self._detect_target(df, None)
        else:
            detected_target = target_column

        problem_type = self._classify_problem(df[detected_target])
        return {"problem_type": problem_type, "target": detected_target, "auto_detected": True}

    def _detect_target(self, df: pd.DataFrame, hint_problem: str | None) -> str:
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        non_numeric = [c for c in df.columns if c not in numeric_cols]

        if hint_problem == "classification" and non_numeric:
            candidates = [c for c in non_numeric if df[c].nunique() <= self.CLASSIFICATION_THRESHOLD_UNIQUE]
            if candidates:
                return min(candidates, key=lambda c: df[c].nunique())
        if hint_problem == "regression" and numeric_cols:
            return numeric_cols[-1]

        last_numeric = numeric_cols[-1] if numeric_cols else None
        if last_numeric and df[last_numeric].nunique() <= self.CLASSIFICATION_THRESHOLD_UNIQUE:
            return last_numeric
        if last_numeric:
            return last_numeric
        return df.columns[-1]

    def _classify_problem(self, series: pd.Series) -> str:
        if pd.api.types.is_string_dtype(series) or isinstance(series.dtype, pd.CategoricalDtype):
            return "classification"
        if series.nunique() <= self.CLASSIFICATION_THRESHOLD_UNIQUE:
            return "classification"
        return "regression"

    # ------------------------------------------------------------------
    # Feature analysis
    # ------------------------------------------------------------------

    def analyze_features(self, df: pd.DataFrame, target: str) -> dict:
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        categorical_cols = df.select_dtypes(include=["object", "category", "string"]).columns.tolist()
        if target in numeric_cols:
            numeric_cols.remove(target)
        if target in categorical_cols:
            categorical_cols.remove(target)

        feature_columns = numeric_cols + categorical_cols
        usable = []
        dropped = []
        for c in feature_columns:
            nunique = df[c].nunique()
            missing_pct = df[c].isna().mean()
            if nunique <= 1:
                dropped.append({"column": c, "reason": "constant"})
            elif missing_pct > 0.9:
                dropped.append({"column": c, "reason": "too_many_missing"})
            else:
                usable.append(c)

        return {
            "feature_columns": usable,
            "numeric_columns": [c for c in usable if c in numeric_cols],
            "categorical_columns": [c for c in usable if c in categorical_cols],
            "dropped_columns": dropped,
            "total_features": len(usable),
        }

    # ------------------------------------------------------------------
    # AutoML run
    # ------------------------------------------------------------------

    def run(self, df: pd.DataFrame, target_column: str | None = None,
            problem_type: str | None = None, primary_metric: str | None = None,
            test_size: float = 0.2, auto_tune: bool = False) -> dict:

        if len(df) < self.MIN_ROWS_FOR_TRAINING:
            raise ValueError(f"Dataset too small for training: {len(df)} rows (min {self.MIN_ROWS_FOR_TRAINING})")

        detected = self.detect_problem(df, target_column, problem_type)
        pt = detected["problem_type"]
        target = detected["target"]
        feature_info = self.analyze_features(df, target)
        feature_columns = feature_info["feature_columns"]

        if not feature_columns:
            raise ValueError("No usable features found after analysis")

        primary = EvaluationEngine.primary_metric_for(pt, primary_metric)

        candidates = list(self.ml_engine.CLASSIFIERS if pt == "classification" else self.ml_engine.REGRESSORS)

        results = []
        best = None
        for model_type in candidates:
            try:
                r = self.ml_engine.train_model(
                    df=df, target_column=target, feature_columns=feature_columns,
                    model_type=model_type, problem_type=pt, test_size=test_size,
                )
                score = EvaluationEngine.score_from_metrics(r["metrics"], primary)
                r["primary_score"] = score
                results.append(r)
                if best is None or score > best["primary_score"]:
                    best = r
            except Exception as e:
                results.append({"model_type": model_type, "error": str(e), "metrics": {}})

        ranked = EvaluationEngine.rank_models(results, pt, primary)

        # Re-tune only the winning candidate's hyperparameters — tuning
        # every screened model would multiply runtime by the search size.
        if auto_tune and ranked and not ranked[0].get("error"):
            winner_type = ranked[0]["model_type"]
            try:
                tuned = self.ml_engine.train_model(
                    df=df, target_column=target, feature_columns=feature_columns,
                    model_type=winner_type, problem_type=pt, test_size=test_size,
                    auto_tune=True,
                )
                ranked[0] = tuned
                ranked = EvaluationEngine.rank_models(ranked, pt, primary)
            except Exception:
                pass

        return {
            "problem_type": pt,
            "target": target,
            "auto_detected_problem": detected["auto_detected"],
            "primary_metric": primary,
            "features_used": feature_columns,
            "feature_analysis": feature_info,
            "models_tested": len([r for r in ranked if not r.get("error")]),
            "best_model": ranked[0]["model_type"] if ranked and not ranked[0].get("error") else None,
            "results": ranked,
        }
