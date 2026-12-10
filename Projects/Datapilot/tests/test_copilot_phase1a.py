"""
Phase 1A tests — context-aware Copilot: routing, grounding modes, context
building, conversation history, sources, hints, and error handling.

The LLM (Ollama) is always stubbed via generator._call_ollama — no external
service is required.

Regression guard (mandatory):
    "Explain what accuracy means in machine learning."
    MUST NOT return "I don't have enough information to answer that."
"""

import asyncio

import pandas as pd
import pytest

from backend.core.rag import generator as gen
from backend.core.query_router import (
    classify_query,
    route_query,
    needs_document_context,
    needs_datapilot_context,
)
from backend.services import rag_service


REFUSAL = "I don't have enough information to answer that."


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

class LLMStub:
    def __init__(self):
        self.answer = "Stub answer."
        self.prompts = []
        self.calls = 0


@pytest.fixture
def llm(monkeypatch):
    state = LLMStub()

    async def _fake_call(ollama_url, ollama_model, prompt):
        state.prompts.append(prompt)
        state.calls += 1
        return state.answer

    monkeypatch.setattr("backend.core.rag.generator._call_ollama", _fake_call)
    return state


@pytest.fixture(autouse=True)
def clean_stores():
    from backend.stores import datasets
    yield
    for key in list(datasets):
        if str(key).startswith("ph1a"):
            del datasets[key]


def run_chat(question, **kwargs):
    return asyncio.run(rag_service.chat(question=question, **kwargs))


def _add_dataset(key="ph1a_ds", name="ph1a_dataset", rows=1000, cols=3):
    from backend.stores import datasets
    df = pd.DataFrame({f"col_{i}": range(rows) for i in range(cols)})
    df.loc[0:4, "col_0"] = None  # some missing values
    datasets[key] = {"df": df, "name": name}
    return key


def _exp(model_type="random_forest", problem="classification",
         accuracy=0.93, r2=None, model_id="ph1a_m1"):
    metrics = {"accuracy": accuracy, "f1": 0.91} if problem == "classification" else {"r2": accuracy}
    return {
        "model_type": model_type,
        "problem_type": problem,
        "dataset_name": "iris",
        "target_column": "target",
        "model_id": model_id,
        "metrics": metrics,
    }


# ---------------------------------------------------------------------------
# 1–2. General ML questions (the core regression)
# ---------------------------------------------------------------------------

def test_regression_accuracy_question_not_refused(llm):
    llm.answer = (
        "Accuracy is the percentage of predictions a model gets correct — "
        "for example 92 correct predictions out of 100 gives 92% accuracy. "
        "It works best when the classes are balanced."
    )
    result = run_chat("Explain what accuracy means in machine learning.")

    assert result["answer"] == llm.answer
    assert REFUSAL not in result["answer"]
    assert "don't have enough information" not in result["answer"]
    assert result["categories"] == ["GENERAL"]
    assert result["mode"] == "general"
    assert llm.calls == 1
    # General prompts must NOT impose context-only grounding
    assert "Answer ONLY using the provided context" not in llm.prompts[0]
    assert "GENERAL KNOWLEDGE" in llm.prompts[0]


def test_general_overfitting_question(llm):
    result = run_chat("What is overfitting?")
    assert result["categories"] == ["GENERAL"]
    assert result["mode"] == "general"
    assert REFUSAL not in result["answer"]
    assert llm.calls == 1


def test_general_grounding_not_applied(llm):
    llm.answer = (
        "Precision is the ratio of true positives to all positive predictions, "
        "while recall is the ratio of true positives to all actual positives."
    )
    result = run_chat("What is precision vs recall?")
    # Full LLM answer passes through — no context filtering in general mode
    assert result["answer"] == llm.answer
    assert result["mode"] == "general"


# ---------------------------------------------------------------------------
# 4. Query routing
# ---------------------------------------------------------------------------

def test_router_accuracy_is_general():
    assert classify_query("Explain what accuracy means in machine learning.") == ["GENERAL"]
    assert classify_query("What is overfitting?") == ["GENERAL"]
    assert classify_query("Explain metrics") == ["GENERAL"]
    assert classify_query("What is cross validation?") == ["GENERAL"]
    assert classify_query("What is RAG?") == ["GENERAL"]
    assert classify_query("hello") == ["GENERAL"]


def test_router_model_for_dataset_is_model_not_dataset_stats():
    cats = classify_query("Which model should I use for my dataset?")
    assert cats[0] == "MODEL"
    assert "MIXED" not in cats
    assert "DATASET" in cats  # kept as context, not as the primary intent


def test_router_mixed_pdf_and_model():
    cats = classify_query("Based on my dataset and the uploaded PDF, what should I do?")
    assert cats[0] == "MIXED"
    assert "DECISION" in cats
    assert "DOCUMENT" in cats
    assert "DATASET" in cats


def test_router_dataset_question():
    assert classify_query("How many missing values are in my dataset?") == ["DATASET"]
    assert classify_query("Which columns have missing values?")[0] == "DATASET"


def test_router_second_person_anchors_route_to_context():
    # "your dataset"/"your models" refer to DataPilot state — routing them to
    # GENERAL made the Copilot answer "I'm just a general assistant".
    assert classify_query("Analyze your dataset") == ["DATASET"]
    assert classify_query("Explain your models") == ["MODEL"]
    assert classify_query("Describe your dataset's structure") == ["DATASET"]
    # Unanchored learning phrasing stays GENERAL.
    assert classify_query("Explain what accuracy means in machine learning.") == ["GENERAL"]


def test_router_document_question():
    assert classify_query("What does the PDF say about accuracy?") == ["DOCUMENT"]
    assert classify_query("Summarize section 3.") == ["DOCUMENT"]


def test_router_xai_vs_model_vs_dataset():
    cats = classify_query("Why did my model predict this?")
    assert cats[0] == "XAI"
    assert "MODEL" in cats
    assert classify_query("How accurate is my model?")[0] == "MODEL"
    assert classify_query("Which model performed best?")[0] == "MODEL"


def test_router_decision_question():
    assert classify_query("What should I do?")[0] == "DECISION"
    assert classify_query("Which customers are at high risk?")[0] == "DECISION"


def test_router_followup_inherits_previous_context():
    history = [
        {"role": "user", "content": "How is my model performing?"},
        {"role": "assistant", "content": "Your model has accuracy 0.93."},
    ]
    route = route_query("Why?", history=history)
    assert route["categories"][0] == "MODEL"
    assert route["mode"] == "grounded"


def test_needs_helpers():
    assert needs_document_context(["MIXED", "DOCUMENT"]) is True
    assert needs_document_context(["DATASET"]) is False
    assert needs_datapilot_context(["DATASET"]) is True
    assert needs_datapilot_context(["GENERAL"]) is False


# ---------------------------------------------------------------------------
# 3 + 9. Dataset mode (grounded) and empty dataset context
# ---------------------------------------------------------------------------

def test_dataset_question_uses_dataset_context(llm):
    ds_id = _add_dataset()
    result = run_chat("How many rows are in my dataset?", dataset_id=ds_id)

    assert result["categories"] == ["DATASET"]
    assert result["mode"] == "grounded"
    assert llm.calls == 1
    assert "ph1a_dataset" in llm.prompts[0]
    assert "Rows:" in llm.prompts[0]
    assert "DATAPILOT CONTEXT" in llm.prompts[0]


def test_dataset_question_without_dataset_is_guided(llm):
    result = run_chat("How many rows are in my dataset?")

    assert result["method"] == "limitation"
    assert "load a dataset first" in result["answer"].lower()
    assert "dataset_none" in result["hints"]
    assert llm.calls == 0  # deterministic — no LLM call needed


def test_dataset_question_with_stale_dataset_id(llm):
    result = run_chat("How many rows are in my dataset?", dataset_id="ph1a_ghost")

    assert result["method"] == "limitation"
    assert "reload" in result["answer"].lower()
    assert "dataset_not_in_memory" in result["hints"]
    assert llm.calls == 0


# ---------------------------------------------------------------------------
# 4 (Doc) + 10. Document / RAG mode and empty document context
# ---------------------------------------------------------------------------

def _patch_docs(monkeypatch, docs, chunks=None, raise_on_list=False, raise_on_retrieve=False):
    def fake_list():
        if raise_on_list:
            raise RuntimeError("chroma unavailable")
        return docs

    def fake_retrieve(query, top_k=5):
        if raise_on_retrieve:
            raise RuntimeError("chroma unavailable")
        return chunks or []

    monkeypatch.setattr("backend.services.rag_service.list_documents", fake_list)
    monkeypatch.setattr("backend.services.rag_service.retrieve_context", fake_retrieve)


def test_document_question_grounded_with_sources(monkeypatch, llm):
    chunks = [{
        "text": "Revenue grew by 20% last year across all regions.",
        "metadata": {"source": "annual_report.pdf", "page": 12},
    }]
    _patch_docs(monkeypatch, docs=[{"filename": "annual_report.pdf"}], chunks=chunks)
    # Force the LLM path (extractive shortcut is tested separately)
    monkeypatch.setattr("backend.core.rag.generator._extractive_answer", lambda q, c: "")
    llm.answer = "Revenue grew by 20% last year according to the annual report."

    result = run_chat("What does the PDF say about revenue?")

    assert result["categories"] == ["DOCUMENT"]
    assert result["mode"] == "grounded"
    assert llm.calls == 1
    assert "DOCUMENT CONTEXT" in llm.prompts[0]
    assert "Revenue grew by 20%" in llm.prompts[0]
    # Grounded answer survives (supported by the chunk) and carries sources
    assert "Revenue grew by 20%" in result["answer"]
    assert result["sources"] == [{"document": "annual_report.pdf", "page": 12}]


def test_document_question_no_documents_guided(monkeypatch, llm):
    _patch_docs(monkeypatch, docs=[], chunks=[])
    result = run_chat("What does the PDF say about revenue?")

    assert result["method"] == "limitation"
    assert "Upload a PDF" in result["answer"]
    assert "documents_none" in result["hints"]
    assert llm.calls == 0


def test_document_retrieval_error_is_friendly(monkeypatch, llm):
    _patch_docs(monkeypatch, docs=None, chunks=None, raise_on_list=True)
    result = run_chat("What does the PDF say about revenue?")

    assert result["method"] == "limitation"
    assert "couldn't retrieve" in result["answer"]
    assert "documents_retrieval_error" in result["hints"]
    assert llm.calls == 0


# ---------------------------------------------------------------------------
# 5 + 11. Model mode and missing model_id
# ---------------------------------------------------------------------------

def test_model_question_uses_experiment_context(llm):
    result = run_chat(
        "How is my model performing?",
        experiments=[_exp()],
    )

    assert result["categories"][0] == "MODEL"
    assert result["mode"] == "grounded"
    assert llm.calls == 1
    assert "random_forest" in llm.prompts[0]
    assert "0.93" in llm.prompts[0]
    assert "Experiment history" in llm.prompts[0]


def test_model_question_without_model_guided(llm):
    result = run_chat("Which model performed best?")

    assert result["method"] == "limitation"
    assert "active trained model" in result["answer"]
    assert "model_none" in result["hints"]
    assert llm.calls == 0


# ---------------------------------------------------------------------------
# 5b. Model-selection hotfix: general vs anchored vs experiment-aware
# ---------------------------------------------------------------------------

def test_model_selection_general_not_refused(llm):
    llm.answer = (
        "There's no single best model for every dataset. For classification, "
        "common choices include Logistic Regression, Random Forest, Gradient "
        "Boosting/XGBoost, and SVM. If you load your dataset, I can compare "
        "models on your actual data."
    )
    result = run_chat("Which model should I use?")

    assert result["mode"] == "general"
    assert "MODEL_SELECTION_GENERAL" in result["categories"]
    assert result["method"] != "limitation"
    assert result["answer"] == llm.answer          # full answer, no filtering
    assert REFUSAL not in result["answer"]
    assert "don't have enough information" not in result["answer"]
    assert llm.calls == 1                          # reached Ollama
    # the general model-selection guidance must be in the prompt
    assert "universally best" in llm.prompts[0]
    assert "Answer ONLY using the provided context" not in llm.prompts[0]


def test_model_selection_for_classification_is_general(llm):
    result = run_chat("Which model should I use for classification?")

    assert result["mode"] == "general"
    assert "MODEL_SELECTION_GENERAL" in result["categories"]
    assert result["method"] != "limitation"
    assert "don't have enough information" not in result["answer"]
    assert llm.calls == 1


def test_model_selection_for_regression_is_general(llm):
    result = run_chat("Which model should I use for regression?")

    assert result["mode"] == "general"
    assert "MODEL_SELECTION_GENERAL" in result["categories"]
    assert result["method"] != "limitation"
    assert "don't have enough information" not in result["answer"]
    assert llm.calls == 1


def test_model_selection_for_my_dataset_uses_dataset_context(llm):
    ds_id = _add_dataset()   # no experiments loaded — dataset alone is enough

    result = run_chat("Which model should I use for my dataset?", dataset_id=ds_id)

    assert result["mode"] == "grounded"
    assert result["categories"][0] == "MODEL"
    assert "DATASET" in result["categories"]
    assert "MODEL_SELECTION" in result["categories"]
    assert result["method"] != "limitation"        # NOT the missing-model refusal
    assert llm.calls == 1
    assert "ph1a_dataset" in llm.prompts[0]
    assert "Model selection request" in llm.prompts[0]
    assert "question about the USER's data" in llm.prompts[0]
    # must not invent the problem type
    assert "Problem type: not yet determined" in llm.prompts[0]


def test_model_selection_dataset_missing_uses_available_context(llm):
    # anchored to "my dataset" but no dataset loaded — optional context:
    # hint instead of a hard limitation, experiments still used
    result = run_chat(
        "Which model should I use for my dataset?",
        experiments=[_exp()],
    )

    assert result["method"] != "limitation"
    assert "dataset_none" in result["hints"]
    assert llm.calls == 1
    assert "random_forest" in llm.prompts[0]


def test_model_selection_based_on_experiments(llm):
    result = run_chat(
        "Which model should I use based on my experiments?",
        experiments=[_exp()],
    )

    assert result["mode"] == "grounded"
    assert "MODEL" in result["categories"]
    assert "MODEL_SELECTION" in result["categories"]
    assert result["method"] != "limitation"
    assert llm.calls == 1
    assert "Experiment history" in llm.prompts[0]
    assert "0.93" in llm.prompts[0]
    assert "winning metric value" in llm.prompts[0]


def test_performed_best_uses_experiment_context(llm):
    result = run_chat("Which model performed best?", experiments=[_exp()])

    assert result["method"] != "limitation"
    assert llm.calls == 1
    assert "random_forest" in llm.prompts[0]
    assert "Experiment history" in llm.prompts[0]


def test_router_model_selection_variants():
    for q in (
        "Which model should I use?",
        "Which model should I use for classification?",
        "Which model should I use for regression?",
    ):
        route = route_query(q)
        assert route["mode"] == "general", q
        assert "MODEL_SELECTION_GENERAL" in route["categories"], q
        assert not route["families"], q          # no context required

    anchored = route_query("Which model should I use for my dataset?")
    assert anchored["mode"] == "grounded"
    assert anchored["categories"][0] == "MODEL"
    assert "DATASET" in anchored["categories"]
    assert "MODEL_SELECTION" in anchored["categories"]

    based_on_data = route_query("Which model should I use based on my dataset?")
    assert based_on_data["mode"] == "grounded"
    assert "MODEL_SELECTION" in based_on_data["categories"]

    based_on_exp = route_query("Which model should I use based on my experiments?")
    assert based_on_exp["mode"] == "grounded"
    assert "MODEL" in based_on_exp["categories"]

    best = route_query("Which model performed best on my dataset?")
    assert best["mode"] == "grounded"
    assert best["categories"][0] == "MODEL"


# ---------------------------------------------------------------------------
# 6. XAI mode
# ---------------------------------------------------------------------------

def test_xai_question_uses_shap_context(monkeypatch, llm):
    monkeypatch.setattr(
        "backend.services.rag_service.build_xai_context",
        lambda model_id: "Model explanation (SHAP):\n  monthly_charges: 0.4200\n  contract_type: 0.3100",
    )
    result = run_chat("Why did my model predict this?", model_id="ph1a_m1")

    assert result["categories"][0] == "XAI"
    assert llm.calls == 1
    assert "monthly_charges" in llm.prompts[0]


def test_xai_question_without_model_guided(llm):
    result = run_chat("Why was this prediction flagged?")

    assert result["method"] == "limitation"
    assert "model training" in result["answer"]
    assert llm.calls == 0


# ---------------------------------------------------------------------------
# 7. Decision mode
# ---------------------------------------------------------------------------

def test_decision_question_without_model_guided(llm):
    result = run_chat("What should I do?")

    assert result["method"] == "limitation"
    assert "train a model" in result["answer"].lower()
    assert llm.calls == 0


def test_decision_question_with_experiments_uses_status_context(llm):
    result = run_chat("What should I do?", experiments=[_exp()])

    assert llm.calls == 1
    assert "Decision intelligence status:" in llm.prompts[0]
    assert "random_forest" in llm.prompts[0]


# ---------------------------------------------------------------------------
# 8. Mixed mode
# ---------------------------------------------------------------------------

def test_mixed_question_combines_document_and_dataset(monkeypatch, llm):
    ds_id = _add_dataset(key="ph1a_mix", name="mix_ds", rows=200, cols=2)
    chunks = [{
        "text": "The report recommends a threshold of 0.75 for approvals.",
        "metadata": {"source": "policy.pdf", "page": 3},
    }]
    _patch_docs(monkeypatch, docs=[{"filename": "policy.pdf"}], chunks=chunks)
    monkeypatch.setattr("backend.core.rag.generator._extractive_answer", lambda q, c: "")
    llm.answer = "Based on your documents, a threshold of 0.75 is recommended."

    result = run_chat(
        "Based on my dataset and the uploaded PDF, what should I do?",
        dataset_id=ds_id,
        experiments=[_exp()],
    )

    assert result["categories"][0] == "MIXED"
    assert "DECISION" in result["categories"]
    assert "DOCUMENT" in result["categories"]
    assert result["mode"] == "mixed"
    assert llm.calls == 1
    assert "mix_ds" in llm.prompts[0]
    assert "DOCUMENT CONTEXT" in llm.prompts[0]
    assert "MIXED" in llm.prompts[0]


# ---------------------------------------------------------------------------
# 12. Conversation history
# ---------------------------------------------------------------------------

def test_history_is_sent_and_bounded(llm):
    history = []
    for i in range(20):
        history.append({"role": "user", "content": f"prior question {i}"})
        history.append({"role": "assistant", "content": f"prior answer {i}"})

    run_chat("What is underfitting?", messages=history)

    prompt = llm.prompts[0]
    assert "Conversation History:" in prompt
    assert "prior question 19" in prompt
    assert "prior answer 19" in prompt
    assert "prior question 0" not in prompt
    assert prompt.count("User: ") <= 8  # bounded window, not the whole chat


# ---------------------------------------------------------------------------
# 13. Sources (extractive path regression: sources were previously [])
# ---------------------------------------------------------------------------

def test_extractive_answer_returns_sources():
    result = asyncio.run(gen.generate_answer(
        question="What was the revenue?",
        document_chunks=[{
            "text": "Revenue grew by 20% last year across all regions.",
            "metadata": {"source": "annual_report.pdf", "page": 12},
        }],
        datapilot_context="",
        messages=[],
        ollama_url="http://localhost:0/api/generate",
        ollama_model="stub",
    ))
    assert result["method"] == "extractive"
    assert "Revenue grew by 20%" in result["answer"]
    assert result["sources"] == [{"document": "annual_report.pdf", "page": 12}]


# ---------------------------------------------------------------------------
# 14. Ollama failure handling
# ---------------------------------------------------------------------------

def test_ollama_failure_is_friendly(llm, monkeypatch):
    async def _boom(url, model, prompt):
        raise RuntimeError("connection refused to http://localhost:11434")

    monkeypatch.setattr("backend.core.rag.generator._call_ollama", _boom)
    result = run_chat("What is underfitting?")

    assert result["method"] == "error"
    assert "Ollama is running" in result["answer"]
    assert "Traceback" not in result["answer"]
    assert "11434" not in result["answer"]
    assert "connection refused" not in result["answer"]


# ---------------------------------------------------------------------------
# 15. Grounding behavior
# ---------------------------------------------------------------------------

def test_grounded_answer_rejects_fabricated_dataset_numbers(llm):
    ds_id = _add_dataset(rows=1000)
    llm.answer = "There are 2500 rows in your dataset."

    result = run_chat("How many rows are in my dataset?", dataset_id=ds_id)

    assert "2500" not in result["answer"]
    assert "loaded dataset or documents" in result["answer"]


def test_grounded_answer_keeps_supported_claims(llm):
    ds_id = _add_dataset(rows=1000)
    llm.answer = "Your dataset ph1a_dataset has 1000 rows and 3 columns."

    result = run_chat("How many rows are in my dataset?", dataset_id=ds_id)

    assert "1000" in result["answer"]
    assert result["method"] == "ollama_grounded"


def test_mixed_grounding_keeps_general_claims_drops_unsupported_user_claims(llm):
    ds_id = _add_dataset(key="ph1a_mixed", name="mixed_ds", rows=500, cols=2)
    llm.answer = (
        "Cross validation splits data into folds to estimate generalization. "
        "Your dataset has 99999 rows."
    )

    result = run_chat(
        "Why is cross validation important for my dataset and what should I do?",
        dataset_id=ds_id,
        experiments=[_exp()],
    )

    assert "99999" not in result["answer"]


# ---------------------------------------------------------------------------
# Contract shape
# ---------------------------------------------------------------------------

def test_chat_response_contract(llm):
    result = run_chat("What is accuracy in machine learning?")
    for key in ("answer", "sources", "categories", "mode", "hints", "method"):
        assert key in result
