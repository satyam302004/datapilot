"""
Recommendation Engine — Rule-based business recommendations.

Generates structured, explainable recommendations from predictions,
risk scores, feature importance, and SHAP contributions.
"""

import numpy as np


class RecommendationEngine:

    @staticmethod
    def generate_from_prediction(prediction, risk: dict, feature_importance: list,
                                 shap_contributions: list | None = None,
                                 problem_type: str = "classification",
                                 business_thresholds: dict | None = None) -> list:
        recommendations = []
        thresholds = business_thresholds or {}

        recommendations.extend(
            RecommendationEngine._risk_recommendations(risk, thresholds)
        )
        recommendations.extend(
            RecommendationEngine._feature_recommendations(feature_importance, shap_contributions)
        )
        recommendations.extend(
            RecommendationEngine._prediction_recommendations(prediction, problem_type, thresholds)
        )

        seen = set()
        unique = []
        for r in recommendations:
            key = (r["title"], r["category"])
            if key not in seen:
                seen.add(key)
                unique.append(r)

        unique.sort(key=lambda x: {"HIGH": 0, "MEDIUM": 1, "LOW": 2}.get(x["priority"], 3))
        return unique

    @staticmethod
    def _risk_recommendations(risk: dict, thresholds: dict) -> list:
        recs = []
        level = risk.get("level", "LOW")
        score = risk.get("score", 0)

        if level == "CRITICAL":
            recs.append({
                "priority": "HIGH",
                "category": "RISK",
                "title": "Critical risk requires immediate action",
                "recommendation": "Review this prediction carefully before proceeding. Consider manual verification.",
                "reason": f"Risk score is {score:.1f}/100 (CRITICAL)",
                "supporting_features": [],
            })
        elif level == "HIGH":
            recs.append({
                "priority": "HIGH",
                "category": "RISK",
                "title": "Elevated risk detected",
                "recommendation": "Additional validation recommended. Check input data quality.",
                "reason": f"Risk score is {score:.1f}/100 (HIGH)",
                "supporting_features": [],
            })
        elif level == "MEDIUM":
            recs.append({
                "priority": "MEDIUM",
                "category": "RISK",
                "title": "Moderate risk level",
                "recommendation": "Monitor this prediction. No immediate action required.",
                "reason": f"Risk score is {score:.1f}/100 (MEDIUM)",
                "supporting_features": [],
            })
        return recs

    @staticmethod
    def _feature_recommendations(feature_importance: list, shap_contributions: list | None = None) -> list:
        recs = []
        if not feature_importance:
            return recs

        top = feature_importance[:3]
        top_names = [f["feature"] for f in top]

        shap_map = {}
        if shap_contributions:
            for c in shap_contributions:
                shap_map[c["feature"]] = c

        top_risk_features = []
        top_positive_features = []
        for name in top_names:
            if name in shap_map:
                c = shap_map[name]
                if c.get("direction") == "positive":
                    top_positive_features.append(name)
                else:
                    top_risk_features.append(name)

        if top_risk_features:
            recs.append({
                "priority": "MEDIUM",
                "category": "FEATURE",
                "title": "Key risk-increasing features identified",
                "recommendation": f"Investigate: {', '.join(top_risk_features)}. These features contribute most to the prediction outcome.",
                "reason": "These features have the strongest influence on the current prediction",
                "supporting_features": top_risk_features,
            })

        if top_positive_features:
            recs.append({
                "priority": "LOW",
                "category": "FEATURE",
                "title": "Positive contributing features",
                "recommendation": f"These features support favorable outcome: {', '.join(top_positive_features)}",
                "reason": "These features positively influence the prediction",
                "supporting_features": top_positive_features,
            })

        if not top_risk_features and not top_positive_features:
            recs.append({
                "priority": "LOW",
                "category": "FEATURE",
                "title": "Top predictive features identified",
                "recommendation": f"Most important features: {', '.join(top_names)}. Consider monitoring these in future predictions.",
                "reason": "These are the most influential features in the model",
                "supporting_features": top_names,
            })

        return recs

    @staticmethod
    def _prediction_recommendations(prediction, problem_type: str, thresholds: dict) -> list:
        recs = []
        high_threshold = thresholds.get("high_risk_threshold", 0.7)
        low_threshold = thresholds.get("low_confidence_threshold", 0.5)

        if problem_type == "classification":
            if isinstance(prediction, dict):
                proba = prediction.get("probability")
                if proba is not None and proba < low_threshold:
                    recs.append({
                        "priority": "MEDIUM",
                        "category": "CONFIDENCE",
                        "title": "Low prediction confidence",
                        "recommendation": "Consider collecting more data or using ensemble methods for this prediction.",
                        "reason": f"Model confidence is {proba:.2%}, below threshold of {low_threshold:.2%}",
                        "supporting_features": [],
                    })
        elif problem_type == "regression":
            if isinstance(prediction, (int, float)):
                upper = thresholds.get("regression_upper", None)
                lower = thresholds.get("regression_lower", None)
                if upper is not None and prediction > upper:
                    recs.append({
                        "priority": "HIGH",
                        "category": "OUTLIER",
                        "title": "Prediction exceeds upper threshold",
                        "recommendation": f"Prediction value {prediction:.4f} exceeds defined upper bound of {upper}. Verify input data.",
                        "reason": "Value is above the expected business range",
                        "supporting_features": [],
                    })
                if lower is not None and prediction < lower:
                    recs.append({
                        "priority": "HIGH",
                        "category": "OUTLIER",
                        "title": "Prediction below lower threshold",
                        "recommendation": f"Prediction value {prediction:.4f} is below defined lower bound of {lower}. Verify input data.",
                        "reason": "Value is below the expected business range",
                        "supporting_features": [],
                    })

        return recs

    @staticmethod
    def generate_from_automl(automl_results: dict) -> list:
        recs = []
        best = automl_results.get("best_model")
        tested = automl_results.get("models_tested", 0)
        results = automl_results.get("results", [])

        if best:
            recs.append({
                "priority": "HIGH",
                "category": "MODEL",
                "title": f"Best model: {best}",
                "recommendation": f"AutoML tested {tested} models. '{best}' achieved the highest score. Consider using this model for production.",
                "reason": f"Selected as best by {automl_results.get('primary_metric', 'primary metric')}",
                "supporting_features": [],
            })

        if tested and tested >= 5:
            recs.append({
                "priority": "LOW",
                "category": "MODEL",
                "title": "Comprehensive model search completed",
                "recommendation": f"Tested {tested} models — good coverage of the model space.",
                "reason": "Sufficient models evaluated for reliable selection",
                "supporting_features": [],
            })

        return recs
