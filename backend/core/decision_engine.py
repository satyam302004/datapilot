"""
Decision Intelligence Engine — Prediction insights, risk scoring, what-if analysis.

Converts raw model predictions into actionable intelligence.
"""

import numpy as np
import pandas as pd
from sklearn.preprocessing import LabelEncoder


class DecisionEngine:

    RISK_THRESHOLDS = {"low": 25, "medium": 50, "high": 75}

    # ------------------------------------------------------------------
    # Prediction insights
    # ------------------------------------------------------------------

    @staticmethod
    def classification_insights(y_pred, y_proba=None, target_names=None, threshold=0.5) -> dict:
        predictions = y_pred.tolist() if hasattr(y_pred, 'tolist') else list(y_pred)
        n = len(predictions)

        unique, counts = np.unique(predictions, return_counts=True)
        distribution = {str(k): int(v) for k, v in zip(unique, counts)}

        insights = {
            "total_predictions": n,
            "predictions": predictions,
            "class_distribution": distribution,
        }

        if y_proba is not None:
            probs = np.array(y_proba)
            if probs.ndim == 1:
                probs = probs.reshape(-1, 1)

            max_probs = probs.max(axis=1)
            confidence = float(max_probs.mean())
            min_confidence = float(max_probs.min())

            low_conf_mask = max_probs < threshold
            high_risk_mask = max_probs < (1 - threshold)

            insights["average_confidence"] = round(confidence, 4)
            insights["min_confidence"] = round(min_confidence, 4)
            insights["low_confidence_count"] = int(low_conf_mask.sum())
            insights["low_confidence_predictions"] = [
                {"index": int(i), "prediction": predictions[i], "confidence": round(float(max_probs[i]), 4)}
                for i in np.where(low_conf_mask)[0]
            ]
            insights["high_risk_count"] = int(high_risk_mask.sum())
        else:
            insights["average_confidence"] = None
            insights["low_confidence_count"] = 0
            insights["low_confidence_predictions"] = []
            insights["high_risk_count"] = 0

        return insights

    @staticmethod
    def regression_insights(y_pred) -> dict:
        predictions = np.array(y_pred, dtype=float)
        return {
            "total_predictions": len(predictions),
            "predictions": predictions.tolist(),
            "mean": round(float(predictions.mean()), 4),
            "std": round(float(predictions.std()), 4),
            "min": round(float(predictions.min()), 4),
            "max": round(float(predictions.max()), 4),
            "median": round(float(np.median(predictions)), 4),
            "percentile_25": round(float(np.percentile(predictions, 25)), 4),
            "percentile_75": round(float(np.percentile(predictions, 75)), 4),
            "outlier_count": int(DecisionEngine._detect_outlier_count(predictions)),
        }

    @staticmethod
    def _detect_outlier_count(values: np.ndarray) -> int:
        q1, q3 = np.percentile(values, [25, 75])
        iqr = q3 - q1
        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr
        return int(((values < lower) | (values > upper)).sum())

    # ------------------------------------------------------------------
    # Risk scoring
    # ------------------------------------------------------------------

    @staticmethod
    def risk_score(probability: float, uncertainty: float = 0.0,
                   outlier_flag: bool = False, custom_weights: dict | None = None) -> dict:
        weights = custom_weights or {"probability": 0.5, "uncertainty": 0.3, "outlier": 0.2}

        prob_score = (1 - probability) * 100
        unc_score = uncertainty * 100
        out_score = 100 if outlier_flag else 0

        raw = (weights["probability"] * prob_score
               + weights["uncertainty"] * unc_score
               + weights["outlier"] * out_score)

        raw = max(0.0, min(100.0, raw))
        level = DecisionEngine._risk_level(raw)

        return {
            "score": round(raw, 2),
            "level": level,
            "components": {
                "probability_score": round(prob_score, 2),
                "uncertainty_score": round(unc_score, 2),
                "outlier_score": round(out_score, 2),
            },
        }

    @staticmethod
    def _risk_level(score: float) -> str:
        if score <= 25:
            return "LOW"
        elif score <= 50:
            return "MEDIUM"
        elif score <= 75:
            return "HIGH"
        return "CRITICAL"

    @staticmethod
    def batch_risk_scores(probabilities, uncertainties=None, outlier_flags=None) -> list:
        n = len(probabilities)
        if uncertainties is None:
            uncertainties = [0.0] * n
        if outlier_flags is None:
            outlier_flags = [False] * n
        return [
            DecisionEngine.risk_score(p, u, o)
            for p, u, o in zip(probabilities, uncertainties, outlier_flags)
        ]

    # ------------------------------------------------------------------
    # What-if analysis
    # ------------------------------------------------------------------

    @staticmethod
    def what_if(model, original_row: dict, modified_features: dict,
                feature_columns: list, problem_type: str, label_encoders: dict | None = None) -> dict:
        for f in modified_features:
            if f not in feature_columns:
                raise ValueError(f"Feature '{f}' not found. Available: {feature_columns}")

        original_input = {f: original_row.get(f, 0) for f in feature_columns}
        new_input = {**original_input, **modified_features}

        original_pred = DecisionEngine._single_predict(model, original_input, feature_columns, problem_type, label_encoders)
        new_pred = DecisionEngine._single_predict(model, new_input, feature_columns, problem_type, label_encoders)

        changed = []
        for f in modified_features:
            if f in original_row:
                changed.append({
                    "feature": f,
                    "original_value": original_row[f],
                    "new_value": modified_features[f],
                })

        prediction_change = None
        if problem_type == "regression":
            prediction_change = round(new_pred["prediction"] - original_pred["prediction"], 4)

        return {
            "original_prediction": original_pred["prediction"],
            "new_prediction": new_pred["prediction"],
            "original_proba": original_pred.get("probability"),
            "new_proba": new_pred.get("probability"),
            "changed_features": changed,
            "prediction_change": prediction_change,
            "interpretation": DecisionEngine._interpret_change(original_pred, new_pred, problem_type),
        }

    @staticmethod
    def _single_predict(model, row_dict: dict, feature_columns: list,
                        problem_type: str, label_encoders: dict | None = None) -> dict:
        X = pd.DataFrame([{f: row_dict.get(f, 0) for f in feature_columns}])

        for col in X.select_dtypes(include=["object", "category", "string"]).columns:
            if label_encoders and col in label_encoders:
                le = label_encoders[col]
                val = str(X[col].iloc[0])
                if val in le.classes_:
                    X[col] = le.transform([val])[0]
                else:
                    X[col] = 0
            else:
                X[col] = 0

        for col in X.select_dtypes(include=[np.number]).columns:
            X[col] = pd.to_numeric(X[col], errors='coerce').fillna(0)

        prediction = model.predict(X)[0]
        result = {"prediction": prediction}

        if hasattr(model, "predict_proba"):
            proba = model.predict_proba(X)[0]
            result["probability"] = round(float(max(proba)), 4)
            result["probabilities"] = [round(float(p), 4) for p in proba]

        return result

    @staticmethod
    def _interpret_change(original: dict, new: dict, problem_type: str) -> str:
        if problem_type == "classification":
            orig_pred = original["prediction"]
            new_pred = new["prediction"]
            if str(orig_pred) == str(new_pred):
                orig_prob = original.get("probability", 0)
                new_prob = new.get("probability", 0)
                if new_prob > orig_prob:
                    return f"Prediction unchanged ({new_pred}), but confidence increased ({orig_prob:.2%} → {new_prob:.2%})"
                elif new_prob < orig_prob:
                    return f"Prediction unchanged ({new_pred}), but confidence decreased ({orig_prob:.2%} → {new_prob:.2%})"
                return f"Prediction unchanged ({new_pred}) with same confidence"
            return f"Prediction changed from {orig_pred} to {new_pred}"
        else:
            change = new["prediction"] - original["prediction"]
            pct = (change / abs(original["prediction"]) * 100) if original["prediction"] != 0 else 0
            direction = "increased" if change > 0 else "decreased"
            return f"Prediction {direction} by {abs(change):.4f} ({pct:+.1f}%)"

    # ------------------------------------------------------------------
    # Scenario comparison
    # ------------------------------------------------------------------

    @staticmethod
    def compare_scenarios(model, baseline_row: dict, scenarios: list[dict],
                          feature_columns: list, problem_type: str,
                          label_encoders: dict | None = None) -> dict:
        baseline = DecisionEngine._single_predict(
            model, baseline_row, feature_columns, problem_type, label_encoders
        )

        results = []
        for scenario in scenarios:
            name = scenario.get("name", "Unnamed")
            changes = scenario.get("changes", {})
            what_if = DecisionEngine.what_if(
                model, baseline_row, changes, feature_columns, problem_type, label_encoders
            )

            diff_from_baseline = None
            if problem_type == "regression":
                diff_from_baseline = round(what_if["new_prediction"] - baseline["prediction"], 4)

            results.append({
                "scenario_name": name,
                "changes": changes,
                "prediction": what_if["new_prediction"],
                "probability": what_if.get("new_proba"),
                "difference_from_baseline": diff_from_baseline,
                "interpretation": what_if["interpretation"],
            })

        return {
            "baseline_prediction": baseline["prediction"],
            "baseline_probability": baseline.get("probability"),
            "scenarios": results,
        }

    # ------------------------------------------------------------------
    # Decision summary
    # ------------------------------------------------------------------

    @staticmethod
    def decision_summary(prediction_result: dict, risk_result: dict,
                         recommendations: list, model_info: dict,
                         top_drivers: list | None = None) -> dict:
        return {
            "model": model_info.get("model_name", "Unknown"),
            "model_type": model_info.get("model_type", "Unknown"),
            "problem_type": model_info.get("problem_type", "Unknown"),
            "prediction_summary": prediction_result,
            "risk_summary": risk_result,
            "top_drivers": top_drivers or [],
            "recommendations": recommendations,
            "decision_notes": DecisionEngine._decision_notes(risk_result, recommendations),
        }

    @staticmethod
    def _decision_notes(risk: dict, recommendations: list) -> list:
        notes = []
        level = risk.get("level", "LOW")
        if level == "CRITICAL":
            notes.append("Immediate attention required — critical risk detected")
        elif level == "HIGH":
            notes.append("Elevated risk — review recommended before proceeding")
        elif level == "MEDIUM":
            notes.append("Moderate risk — monitor and consider mitigation")
        else:
            notes.append("Risk is within acceptable range")

        high_priority = [r for r in recommendations if r.get("priority") == "HIGH"]
        if high_priority:
            notes.append(f"{len(high_priority)} high-priority recommendation(s) require action")
        return notes
