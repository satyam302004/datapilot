"""
Query Router — Lightweight query classification for the Copilot.

Determines which context sources are relevant for a given question.
"""

import re


PATTERNS = {
    "DOCUMENT": [
        r"\b(pdf|document|file|upload|paper|report|manual|handbook)\b",
        r"\b(what does (the|this|that) .+ (say|state|mention|contain))\b",
        r"\b(according to|in the document|from the file)\b",
    ],
    "DATASET": [
        r"\b(dataset|data|rows?|columns?|missing|null|nan|empty)\b",
        r"\b(how many|how much|count|describe|summary|statistics)\b",
        r"\b(csv|excel|dataframe|table)\b",
    ],
    "EDA": [
        r"\b(correlat|distribut|outlier|histogram|skew|kurtosis)\b",
        r"\b(eda|explor|visualiz|plot|chart|scatter)\b",
        r"\b(pattern|trend|relationship between)\b",
    ],
    "MODEL": [
        r"\b(model|train|accuracy|precision|recall|f1|auc|r2|rmse|mae)\b",
        r"\b(algorithm|classifier|regressor|predict|evaluate)\b",
        r"\b(overfit|underfit|cross.?valid|test.?size)\b",
    ],
    "XAI": [
        r"\b(why|explain|reason|cause|feature.?importan|shap)\b",
        r"\b(contribut|impact|influence|drive|factor)\b",
        r"\b(why did the model|why was this|what caused)\b",
    ],
    "DECISION": [
        r"\b(risk|recommend|should|decision|action|advice)\b",
        r"\b(what.?if|scenario|compare|alternative)\b",
        r"\b(high.?risk|low.?risk|critical|danger|safe)\b",
    ],
}


def classify_query(question: str) -> list[str]:
    question_lower = question.lower()
    categories = []
    scores = {}

    for category, patterns in PATTERNS.items():
        score = 0
        for pattern in patterns:
            matches = re.findall(pattern, question_lower)
            score += len(matches)
        if score > 0:
            scores[category] = score

    if scores:
        max_score = max(scores.values())
        for cat, score in scores.items():
            if score >= max_score * 0.5:
                categories.append(cat)

    if not categories:
        categories = ["GENERAL"]

    return categories


def needs_document_context(categories: list[str]) -> bool:
    return "DOCUMENT" in categories


def needs_datapilot_context(categories: list[str]) -> bool:
    return any(c in categories for c in ["DATASET", "EDA", "MODEL", "XAI", "DECISION"])
