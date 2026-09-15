"""Tests for application imports and basic configuration."""

import pytest


def test_backend_main_imports():
    from backend.main import app
    assert app is not None
    assert app.title == "DataPilot AI"


def test_config_imports():
    from backend.config import settings
    assert settings.APP_NAME == "DataPilot AI"
    assert "postgresql" in settings.DATABASE_URL


def test_stores_imports():
    from backend.stores import datasets, data_processor, ml_engine
    assert isinstance(datasets, dict)
    assert data_processor is not None
    assert ml_engine is not None


def test_core_engines_imports():
    from backend.core.validation import validate_dataframe, validate_file
    from backend.core.quality import assess_quality
    from backend.core.data_processor import DataProcessor
    from backend.core.ml_engine import MLEngine
    assert callable(validate_dataframe)
    assert callable(validate_file)
    assert callable(assess_quality)


def test_services_imports():
    from backend.services.profiling_service import profile_dataset
    from backend.services.eda_service import run_eda
    assert callable(profile_dataset)
    assert callable(run_eda)


def test_router_imports():
    from backend.api.v1.router import v1_router
    # FastAPI APIRouter uses _IncludedRouter objects; verify count matches expected routers
    assert len(v1_router.routes) == 16  # 6 original + 5 data intelligence + 2 ML intelligence + 1 decision intelligence + 2 business intelligence


def test_automl_engine_imports():
    from backend.core.automl_engine import AutoMLEngine
    engine = AutoMLEngine()
    assert engine is not None


def test_evaluation_engine_imports():
    from backend.core.evaluation_engine import EvaluationEngine
    assert callable(EvaluationEngine.classification_metrics)
    assert callable(EvaluationEngine.regression_metrics)


def test_xai_engine_imports():
    from backend.core.xai_engine import XAIEngine
    assert hasattr(XAIEngine, "global_explanation")
    assert hasattr(XAIEngine, "local_explanation")


def test_model_storage_imports():
    from backend.core.model_storage import save_model, load_model, delete_model
    assert callable(save_model)
    assert callable(load_model)
    assert callable(delete_model)


def test_decision_engine_imports():
    from backend.core.decision_engine import DecisionEngine
    assert hasattr(DecisionEngine, "classification_insights")
    assert hasattr(DecisionEngine, "regression_insights")
    assert hasattr(DecisionEngine, "risk_score")
    assert hasattr(DecisionEngine, "what_if")
    assert hasattr(DecisionEngine, "compare_scenarios")
    assert hasattr(DecisionEngine, "decision_summary")


def test_recommendation_engine_imports():
    from backend.core.recommendation_engine import RecommendationEngine
    assert hasattr(RecommendationEngine, "generate_from_prediction")
    assert hasattr(RecommendationEngine, "generate_from_automl")


def test_decision_service_imports():
    from backend.services.decision_service import (
        prediction_insights, risk_assessment, what_if_analysis,
        scenario_comparison, get_recommendations, decision_summary,
    )
    assert callable(prediction_insights)
    assert callable(risk_assessment)
    assert callable(what_if_analysis)
    assert callable(scenario_comparison)
    assert callable(get_recommendations)
    assert callable(decision_summary)


def test_rag_embedder_imports():
    from backend.core.rag.embedder import get_embeddings, embed_query, embed_documents
    assert callable(embed_query)
    assert callable(embed_documents)


def test_rag_processor_imports():
    from backend.core.rag.processor import process_pdf, extract_text_from_pdf, chunk_text
    assert callable(process_pdf)
    assert callable(extract_text_from_pdf)
    assert callable(chunk_text)


def test_rag_retriever_imports():
    from backend.core.rag.retriever import retrieve, list_documents, delete_document
    assert callable(retrieve)
    assert callable(list_documents)
    assert callable(delete_document)


def test_rag_generator_imports():
    from backend.core.rag.generator import generate_answer, build_context_sections
    assert callable(generate_answer)
    assert callable(build_context_sections)


def test_copilot_context_imports():
    from backend.core.copilot_context import build_full_context, build_dataset_context
    assert callable(build_full_context)
    assert callable(build_dataset_context)


def test_query_router_imports():
    from backend.core.query_router import classify_query, needs_document_context
    assert callable(classify_query)
    assert callable(needs_document_context)


def test_rag_service_imports():
    from backend.services.rag_service import ingest_document, retrieve_context, chat
    assert callable(ingest_document)
    assert callable(retrieve_context)
    assert callable(chat)
