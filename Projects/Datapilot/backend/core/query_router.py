"""
Query Router — deterministic routing for the Copilot.

Routes each question to one or more context families:

    GENERAL   general ML/AI knowledge — no DataPilot context required
    DATASET   questions about the loaded dataset
    DOCUMENT  questions about uploaded documents (RAG)
    MODEL     questions about trained models / experiments
    XAI       questions about why a model predicted something
    DECISION  questions about risks / recommendations / actions
    MIXED     the question needs two or more context sources

route_query() returns the full routing decision:
    {
      "categories": [...ordered tags...],
      "mode": "general" | "grounded" | "mixed",
      "families": set of context sources to build,
      "intents":  set of primary user intents,
      "primary":  the primary family (or None for GENERAL),
    }

classify_query() is kept as a thin backward-compatible wrapper.
"""

import re

# ---------------------------------------------------------------------------
# Family patterns — deliberately few, deterministic, understandable
# ---------------------------------------------------------------------------

FAMILY_PATTERNS = {
    "DOCUMENT": [
        r"\b(pdf|paper|handbook|manual|whitepaper)\b",
        r"\b(document|documents|file|files|report)s?\b.{0,50}\b(say|says|state|states|mention|mentions|contain|contains|recommend|recommends|suggest|suggests|summar\w*|talk\w*)\b",
        r"\b(according to|in the document|from the (file|document|pdf|report)|as (per|stated|mentioned) in)\b",
        r"\b(section \d|page \d+|summarize|summarise|summary of)\b",
        r"\b(uploaded|ingested) (file|document|pdf|files|documents)\b",
    ],
    "DATASET": [
        r"\b(my|our|your|this|the|current|loaded|active) (dataset|data|dataframe|csv|table)\b",
        r"\b(missing values?|null values?|nan values?|missing cells?|missing (data|entries)|duplicate rows?|quality score)\b",
        r"\b(how many|how much|count of)\b.{0,40}\b(rows?|columns?|missing|values|duplicates|entries|records|nulls?)\b",
        r"\b(rows?|columns?|entries|records)\b.{0,25}\b(count|total|number|are there|is there)\b",
        r"\b(which|what|how many) columns?\b.{0,40}\b(missing|null|unique|categorical|numeric|use|drop|target)\b",
        r"\b(target column|as (a |the )?target|class balance|class distribution|label distribution)\b",
        r"\b(most important (features|columns)|feature (names|list|types)|column (names|list|types))\b",
        r"\b(suitable for (classification|regression))\b",
        r"\b(correlat\w*|distribut\w*|outliers?|histograms?|skewness|kurtosis)\b.{0,40}\b(dataset|data|features?|columns?)\b",
        r"\b(dataset|data)\b.{0,25}\b(correlat\w*|distribut\w*|outlier\w*|suitable|structure|shape)\b",
        r"\b(describe|summary|statistics) of (the|my|this) (dataset|data)\b",
    ],
    "MODEL": [
        r"\b(my|our|your|the|this|current|active|best|trained|latest) ('s )?models?\b",
        r"\b(which|what|choose|select|compare|pick)\w* (model|algorithm|classifier|regressor)s?\b",
        r"\bmodels? (performed|perform\w*|accuracy|accurate|best|training|trained|should|predict\w*|evaluate\w*|evaluat\w*|score)\b",
        r"\b(my|the|this) model.{0,50}\b(accuracy|precision|recall|f1|auc|roc|rmse|mae|r2|score|perform\w*|accura\w*|overfit\w*|underfit\w*|improve)\b",
        r"\b(accuracy|precision|recall|f1|auc|roc|rmse|mae|r2)\b.{0,30}\b(my|the|this) model\b",
        r"\b(how (accurate|good|well|bad)) .{0,30}model\b",
        r"\b(overfit\w*|underfit\w*|cross.?valid\w*|test size|hyperparameter\w*)\b.{0,30}\b(my|our|the) model\b",
        r"\b(my|our|the) model\b.{0,40}\b(overfit\w*|underfit\w*|cross.?valid\w*|hyperparameter\w*)\b",
        r"\btrain\w* .{0,25}\bmodels?\b|\bmodels?\b.{0,25}\btrain\w*\b",
        r"\b(experiment|experiments)\b.{0,25}\b(model|metric|accuracy)\b",
        r"\bwhat model am i (using|running)\b",
    ],
    "XAI": [
        r"\bwhy (did|do|does|is|was|were|would|has|have)\b.{0,25}\b(my|the|this|your|a|it)?\s*(model|prediction|classifier|regressor|decision)\b",
        r"\bwhy (was|is|are|were) (this|the|my|it|that)\s*(prediction|decision|classification|flagged|chosen|selected)\b",
        r"\bwhy did (it|this|that)\b.{0,30}\b(predict|classify|flag|score)\w*\b",
        r"\b(feature importance|shap values?|contributing features?|feature contributions?)\b",
        r"\b(which|what) features?\b.{0,35}\b(influence|impact|drive|affect|contribute|matter|determine)\w*\b",
        r"\bfeatures?\b.{0,25}\b(influence|impact|drive|contribute)\w*\b.{0,25}\bmodel\b",
        r"\bexplain.{0,35}\b(prediction|decision|classification|outcome)\b",
        r"\b(reason|why) behind.{0,35}\b(my|the|this|a)?\s*(prediction|model|decision)\b",
    ],
    "DECISION": [
        r"\bwhat should (i|we) (do|take|consider|change)\b",
        r"\b(action|actions|step|steps) (should|to) (i|we) (take|do|consider)\b|\bshould (i|we) take\b",
        r"\bwhich customers\b|\b(people|users|customers)\b.{0,25}\bat (high |low |critical )?risk\b",
        r"\b(high|low|critical|serious) risk\w*\b|\bat risk\b|\brisk level\w*\b|\brisk score\w*\b",
        r"\b(recommend\w*|next steps?|action plan|business decision\w*|decision summary|what to do)\b",
        r"\bwhat (do|would) (you|we) recommend\b",
        r"\bwhat.?if\b|\bscenario compar\w*\b|\bscenarios?\b",
    ],
}

# Priority used to pick the primary family (first match wins).
PRIORITY = ["XAI", "DECISION", "MODEL", "DOCUMENT", "DATASET"]
MODEL_DOMAIN = {"MODEL", "XAI"}

# "What does the PDF say about X?" → the whole question is a document question;
# topic words inside it (accuracy, model evaluation, ...) are NOT separate intents.
DOC_SAY = re.compile(
    r"^what does .{0,40}\b(pdf|document|file|report)\b.{0,40}"
    r"\b(say|state|mention|contain|recommend|suggest)\w*"
)

# Learning/knowledge-seeking phrasing. When present without a user-specific
# anchor, the question is GENERAL even if it contains topic words like
# "missing data" or "feature importance".
LEARNING_INTENT = [
    r"^(what|who|when|where) (is|are|was|were|does|do|did)\b",
    r"^how (do|does|can|would|did) (i|we|you|it|that)\b",
    r"^how to\b",
    r"^(explain|define|describe|understand)\b",
    r"^(handle|list|give|show|teach)\b",
    r"\b(tips|tip|best practices?|guidance|step by step|step-by-step|fundamentals?|basics?)\b",
    r"\bwhat (does|do) .{0,30} mean\b|\bmeaning of\b|\bdifference between\b",
]

# User-specific anchors: the question refers to MY/THIS thing in DataPilot.
ANCHORED = re.compile(
    r"\b(my|our|your|the|this|current|active|loaded|last|latest) "
    r"(dataset|data|dataframe|csv|table|model|models|prediction|predictions|"
    r"result|results|features?|columns?|rows?|experiments?|training runs?|scores?|metrics?)\b"
    r"|\b(my|our|the|this) (missing values|accuracy|quality)\b"
    r"|\bquality score\b"
    r"|\b(the|this|my|that|uploaded) (pdf|paper|document|file|report)\b"
    r"|\b(previous|last|above|earlier) (answer|question|response|one)\b",
    re.I,
)

# Model-selection questions: "my dataset" is background, not a dataset-stat intent.
MODEL_SELECTION = re.compile(
    r"\b(which|what) model\w* .{0,40}\b(use|choose|pick|best|recommend|select)\b"
    r"|\bwhich algorithm (should|do|would)\b|\bwhat algorithm should\b"
)

# "Which model performed best?" asks about actual experiment results — it
# requires experiment/model context even without an explicit anchor.
PERFORMED_BEST = re.compile(
    r"\bperformed best\b|\bbest[- ]performing\b"
    r"|\bwhich models? (was|is|are) (the )?best\b"
    r"|\bwhat model (was|is|are) (the )?best\b"
)

# Short anaphoric follow-ups ("Why?", "Is that correct?") inherit the previous
# user question's routing.
ANAPHOR = re.compile(
    r"^(why|how about|what about|so|because|then|is that|is it|does it|do they|are they)\b"
)
PRONOUN = re.compile(r"\b(it|this|that|they|them|those|these|its)\b")


def _route(categories, families, intents, primary, mode):
    return {
        "categories": categories,
        "mode": mode,
        "families": set(families),
        "intents": set(intents),
        "primary": primary,
    }


def _general_route():
    return _route(["GENERAL"], set(), set(), None, "general")


def _is_anaphoric(q: str) -> bool:
    words = len(q.split())
    if words > 8:
        return False
    return bool(ANAPHOR.match(q) or (words <= 4 and PRONOUN.search(q)))


def _last_user_question(history) -> str | None:
    for m in reversed(history or []):
        if isinstance(m, dict) and m.get("role") == "user" and m.get("content"):
            return str(m["content"])
    return None


def route_query(question: str, history: list | None = None) -> dict:
    q = (question or "").strip().lower()
    if not q:
        return _general_route()

    # --- 1. families from deterministic patterns -------------------------
    families = set()
    for family, patterns in FAMILY_PATTERNS.items():
        if any(re.search(p, q) for p in patterns):
            families.add(family)

    # --- 2. "What does the PDF say about X?" is purely a document question
    if DOC_SAY.search(q):
        families = {"DOCUMENT"}

    anchored = bool(ANCHORED.search(q))

    # --- 2b. MODEL SELECTION intent ---------------------------------------
    # "Which model should I use [for classification/regression]?" with no
    # user-specific anchor ("my dataset", "my experiments", ...) is GENERAL
    # ML knowledge — it must reach Ollama in general mode, never a
    # missing-context limitation.
    is_selection = bool(MODEL_SELECTION.search(q))
    is_perf_best = bool(PERFORMED_BEST.search(q))
    if is_selection and not is_perf_best and not anchored:
        return _route(
            ["GENERAL", "MODEL_SELECTION_GENERAL"], set(), set(), None, "general"
        )

    # --- 3. learning questions without user-specific anchors are GENERAL --
    is_learning = any(re.search(p, q) for p in LEARNING_INTENT)
    if is_learning and not anchored:
        return _general_route()

    # --- 4. no families at all -------------------------------------------
    if not families:
        # Anaphoric short follow-up: inherit the previous question's routing.
        if history and _is_anaphoric(q):
            prev = _last_user_question(history)
            if prev:
                prev_route = route_query(prev, history=None)
                if prev_route["mode"] != "general":
                    return prev_route
        return _general_route()

    # --- 5. intents vs context-only families -----------------------------
    intents = set(families)

    # "Which model should I use for my dataset?" is a MODEL question; the
    # dataset is context, not a dataset-statistics intent.
    if "MODEL" in intents and "DATASET" in intents and MODEL_SELECTION.search(q):
        intents.discard("DATASET")

    # "Why did the model classify this as high risk?" is an XAI question;
    # the risk wording is context, not a decision intent.
    if "XAI" in intents and "DECISION" in intents and re.match(r"\bwhy\b|\bexplain\b", q):
        intents.discard("DECISION")

    # --- 6. MIXED when the intents span >= 2 context sources --------------
    domains = {"MODEL" if f in MODEL_DOMAIN else f for f in intents}
    mixed = len(domains) >= 2

    ordered = [f for f in PRIORITY if f in families]
    primary = next((f for f in ordered if f in intents), ordered[0])
    categories = [primary] + [f for f in ordered if f != primary]
    if mixed:
        categories = ["MIXED"] + categories

    # Tag anchored model-selection questions so the generator can use
    # dataset/experiment-aware selection guidance. "Performed best" is a pure
    # experiment-results question, not a selection question.
    if is_selection and not is_perf_best:
        categories.append("MODEL_SELECTION")

    return _route(categories, families, intents, primary,
                  "mixed" if mixed else "grounded")


def classify_query(question: str) -> list[str]:
    """Backward-compatible wrapper: returns the ordered category tags."""
    return route_query(question)["categories"]


def needs_document_context(categories: list[str]) -> bool:
    return "DOCUMENT" in categories


def needs_datapilot_context(categories: list[str]) -> bool:
    return any(c in categories for c in ["DATASET", "EDA", "MODEL", "XAI", "DECISION"])
