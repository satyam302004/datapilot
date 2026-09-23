# DataPilot AI

**AI-Powered Data Intelligence & Business Decision Platform**

> Merges DataForge ML Experimentation Platform + CLEANchatbot RAG into a single platform for data intelligence, explainable AI, and business decision support.

---

## Overview

DataPilot AI is an end-to-end data intelligence platform that guides users from raw data upload through ML model training, explainable AI insights, and automated business decision generation. It combines:

- **DataForge** — ML Experimentation Platform (10+ algorithms, AutoML, experiment tracking)
- **CLEANchatbot** — RAG pipeline (ChromaDB + Sentence Transformers + Ollama LLM)
- **Decision Intelligence** — Risk scoring, what-if analysis, scenario planning
- **Business Dashboard** — KPIs, model performance, actionable recommendations
- **Report Generation** — JSON and PDF reports with executive summaries

---

## Features

### Data Intelligence
| Feature | Description |
|---------|-------------|
| **Dataset Upload** | CSV/Excel with automatic parsing and metadata extraction |
| **5 Built-in Samples** | Iris, Wine, Breast Cancer, Diabetes, Titanic (sklearn) |
| **Auto-EDA** | Distributions, correlations, outliers, missing value patterns |
| **Data Validation** | Schema checks, type inference, anomaly detection |
| **Quality Assessment** | 0–100 score from missing values, duplicates, constant columns |
| **Data Cleaning** | Fill (mean/median/mode), drop, encode labels, scale, remove outliers |
| **Data Profiling** | Column-level stats, types, distributions, uniqueness |
| **Version Control** | Automatic dataset versioning on cleaning operations |

### ML Intelligence
| Feature | Description |
|---------|-------------|
| **Model Training** | 10 classifiers + 9 regressors (RF, XGBoost, LightGBM, SVM, KNN, etc.) |
| **Model Comparison** | Side-by-side comparison with auto-ranking by metric |
| **AutoML** | Automated model selection, hyperparameter tuning, cross-validation |
| **Experiment Tracking** | Full PostgreSQL persistence with metrics, params, timestamps |
| **Model Storage** | Filesystem persistence via joblib with absolute paths |
| **XAI (Explainability)** | SHAP-based global + local explanations (Tree, Linear, Kernel Explainers) |

### Decision Intelligence
| Feature | Description |
|---------|-------------|
| **Risk Scoring** | Weighted formula: 50% probability + 30% uncertainty + 20% outlier |
| **What-If Analysis** | Input perturbation → new prediction |
| **Scenario Planning** | Save/compare multiple scenarios with risk levels |
| **Recommendations** | Rule-based actionable suggestions from model + data analysis |
| **Decision Summary** | Full decision package: prediction, risk, drivers, recommendations |

### AI Copilot (RAG)
| Feature | Description |
|---------|-------------|
| **Ollama LLM** | Local inference via `gemma3:4b-it-q4_K_M` (configurable) |
| **RAG Pipeline** | ChromaDB vector store + Sentence Transformers (`all-MiniLM-L6-v2`) |
| **Document Ingestion** | PDF upload → chunking → embedding → retrieval |
| **Context Fusion** | Dataset stats + column info + experiment history + retrieved docs |
| **Query Routing** | Regex-based classification: data_query, general, document, etc. |
| **Fallback** | Rule-based pattern matching when Ollama unavailable |

### Business Intelligence
| Feature | Description |
|---------|-------------|
| **Business Dashboard** | Overview, health score, model performance, prediction insights |
| **Executive Summary** | High-level KPIs and recommendations for leadership |
| **Report Generation** | JSON + PDF reports with charts and executive summaries |
| **Report Download** | Latest report retrieval per dataset |

---

## Architecture

```mermaid
graph TB
    subgraph "Frontend — Vanilla JS SPA"
        UI[Dashboard / Data / Pipeline / Arena / Experiments / AI Copilot]
    end

    subgraph "FastAPI Backend"
        API[v1 Router — 16 sub-routers]
        
        subgraph "Data Intelligence"
            VAL[Validation]
            QUA[Quality]
            CLN[Cleaning]
            PFL[Profiling]
            EDA[EDA]
        end
        
        subgraph "ML Intelligence"
            MLT[Model Training]
            AUTO[AutoML]
            XAI[XAI — SHAP]
            EXP[Experiments]
        end
        
        subgraph "Decision Intelligence"
            DEC[Decision Engine]
            REC[Recommendation Engine]
            BIZ[Business Dashboard]
        end
        
        subgraph "AI Copilot"
            RAG[RAG Pipeline]
            COP[Copilot Chat]
            DOC[Document Management]
        end
        
        subgraph "Reports"
            RPT[JSON + PDF Generation]
        end
    end

    subgraph "Data Stores"
        PG[(PostgreSQL — 7 tables)]
        MEM[(In-Memory — DataFrames, Models)]
        FS[(Filesystem — Model Artifacts, Reports)]
        CHROMA[(ChromaDB — Document Embeddings)]
    end

    subgraph "External"
        OLLAMA[Ollama LLM]
        SHAP_LIB[SHAP Library]
    end

    UI --> API
    API --> VAL & QUA & CLN & PFL & EDA
    API --> MLT & AUTO & XAI & EXP
    API --> DEC & REC & BIZ
    API --> RAG & COP & DOC
    API --> RPT
    
    VAL & QUA & CLN & PFL & EDA --> MEM
    MLT & AUTO & XAI --> MEM & PG & FS
    EXP --> PG
    DEC & REC --> MEM
    RAG --> CHROMA
    COP --> OLLAMA
    RPT --> FS
    BIZ --> MEM & PG
```

### Data Flow Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│                     1.0 USER INTERFACE                               │
│  Dashboard │ Upload │ Analytics │ AutoML │ AI Copilot │ Reports     │
├─────────────────────────────────────────────────────────────────────┤
│                     2.0 FASTAPI BACKEND                               │
│  16 Routers │ Services │ Repositories │ Core Engines                │
├───────────────┬──────────────────┬──────────────────────────────────┤
│ D1 PostgreSQL │ D2 File Storage  │ D3 ChromaDB                      │
│ 7 ORM Models  │ CSV/Excel Upload │ Document Embeddings              │
│ 4 Migrations  │ Model Artifacts  │ RAG Retrieval                    │
│               │ PDF Reports      │                                  │
├───────────────┴──────────────────┴──────────────────────────────────┤
│              DATA INTELLIGENCE PIPELINE                              │
│  3.0 Validation → 4.0 Quality → 5.0 Cleaning → 6.0 Profiling      │
│  7.0 EDA → 8.0 AutoML → 9.0 Evaluation → 10.0 XAI                │
│  11.0 Decision Intelligence                                         │
├─────────────────────────────────────────────────────────────────────┤
│  12.0 AI COPILOT (Ollama + RAG)  │  13.0 REPORT GENERATOR          │
├─────────────────────────────────────────────────────────────────────┤
│  14.0 BUSINESS DECISION DASHBOARD                                   │
│  KPIs │ Insights │ Recommendations │ Risk Scoring │ What-If        │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Project Structure

```
Datapilot/
├── backend/
│   ├── main.py                          # FastAPI app, CORS, static files, startup
│   ├── config.py                        # pydantic-settings (env vars)
│   ├── stores.py                        # In-memory DataFrames, models, engine singletons
│   ├── api/v1/
│   │   ├── router.py                    # Master router (16 sub-routers)
│   │   ├── datasets.py                  # Upload, samples, EDA, columns, preview
│   │   ├── models.py                    # Train, compare
│   │   ├── experiments.py               # List, get, delete
│   │   ├── pipeline.py                  # Preprocessing pipeline
│   │   ├── copilot.py                   # AI Copilot chat + document management
│   │   ├── dashboard.py                 # Dashboard stats
│   │   ├── validation.py                # Dataset + file validation
│   │   ├── quality.py                   # Quality assessment
│   │   ├── cleaning.py                  # Data cleaning + versioning
│   │   ├── profiling.py                 # Column-level profiling
│   │   ├── eda.py                       # Full auto-EDA
│   │   ├── automl.py                    # AutoML pipeline
│   │   ├── explainability.py            # Global + local SHAP explanations
│   │   ├── decision_intelligence.py     # Risk, what-if, scenarios, recommendations
│   │   ├── business_dashboard.py        # 10 business intelligence endpoints
│   │   └── reports.py                   # JSON + PDF report generation
│   ├── core/
│   │   ├── data_processor.py            # EDA, transforms, sample datasets
│   │   ├── ml_engine.py                 # 10 classifiers, 9 regressors, metrics
│   │   ├── experiment_tracker.py        # In-memory experiment log
│   │   ├── ai_copilot.py               # Groq LLM + rule-based fallback
│   │   ├── validation.py               # File + DataFrame validation
│   │   ├── quality.py                   # Quality scoring engine
│   │   ├── cleaning.py                  # Cleaning pipeline with versioning
│   │   ├── profiling.py                 # Column-level profiling
│   │   ├── automl_engine.py             # Automated model selection + tuning
│   │   ├── xai_engine.py               # SHAP-based explainability
│   │   ├── decision_engine.py           # Risk scoring, what-if, scenarios
│   │   ├── recommendation_engine.py     # Rule-based recommendations
│   │   ├── model_storage.py             # Filesystem model persistence (joblib)
│   │   ├── copilot_context.py           # Context fusion builder
│   │   ├── query_router.py              # Regex query classification
│   │   └── rag/
│   │       ├── embedder.py              # Sentence Transformers (all-MiniLM-L6-v2)
│   │       ├── processor.py             # PDF chunking (PyMuPDF)
│   │       ├── retriever.py             # ChromaDB vector store
│   │       └── generator.py             # Ollama text generation
│   ├── db/
│   │   ├── session.py                   # SQLAlchemy engine, Base, get_db
│   │   ├── models.py                    # User, Dataset, DatasetVersion, Experiment,
│   │   │                                #   ModelMetadata, DecisionScenario (String(12) IDs)
│   │   ├── document_model.py            # Document ORM (RAG uploads)
│   │   └── repositories/
│   │       ├── dataset_repo.py          # Dataset CRUD
│   │       └── experiment_repo.py       # Experiment CRUD
│   ├── services/
│   │   ├── dataset_service.py           # Dataset orchestration (DB + in-memory)
│   │   ├── experiment_service.py        # Experiment orchestration
│   │   ├── validation_service.py        # Validation orchestration
│   │   ├── quality_service.py           # Quality orchestration
│   │   ├── cleaning_service.py          # Cleaning orchestration
│   │   ├── profiling_service.py         # Profiling orchestration
│   │   ├── eda_service.py              # EDA orchestration
│   │   ├── automl_service.py            # AutoML orchestration
│   │   ├── xai_service.py              # XAI orchestration
│   │   ├── decision_service.py          # Decision orchestration
│   │   ├── rag_service.py              # RAG orchestration
│   │   ├── business_decision_service.py # Business intelligence aggregation
│   │   └── report_service.py            # JSON + PDF report generation
│   ├── models/                          # Reserved for Pydantic schemas
│   ├── schemas/                         # Reserved for Pydantic schemas
│   ├── ml/                              # Reserved for ML utilities
│   ├── rag/                             # Reserved for RAG utilities
│   ├── workers/                         # Reserved for background jobs
│   ├── storage/                         # Reserved for file storage
│   └── scripts/                         # Reserved for scripts
├── frontend/
│   ├── index.html                       # SPA shell (DataPilot AI branded)
│   ├── css/
│   │   ├── globals.css                  # Design tokens, typography
│   │   ├── components.css               # UI component styles
│   │   └── animations.css              # Keyframe animations
│   └── js/
│       ├── app.js                       # SPA router
│       ├── api.js                       # API client
│       ├── utils.js                     # Shared utilities (XSS-safe)
│       └── pages/
│           ├── dashboard.js             # Stats, quick actions
│           ├── data.js                  # Upload, EDA, preview
│           ├── pipeline.js              # Preprocessing
│           ├── arena.js                 # Model training & comparison
│           ├── experiments.js           # Experiment log
│           └── copilot.js               # AI chat
├── alembic/
│   ├── env.py                           # Alembic config (imports all models)
│   └── versions/
│       ├── fe41ecf2da7c_initial_tables.py
│       ├── b2a1c3d4e5f6_add_model_metadata.py
│       ├── c3d4e5f6a7b8_add_decision_scenarios.py
│       └── d4e5f6a7b8c9_add_documents.py
├── tests/
│   ├── test_data_engine.py
│   ├── test_ml_engine.py
│   ├── test_api_datasets.py
│   ├── test_api_models.py
│   ├── test_api_experiments.py
│   ├── test_api_pipeline.py
│   ├── test_api_copilot.py
│   ├── test_validation.py
│   ├── test_automl.py
│   ├── test_xai.py
│   └── test_decision_intelligence.py
├── alembic.ini
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| **Language** | Python 3.12 |
| **Backend** | FastAPI 0.104+, Uvicorn |
| **Data** | Pandas 2.x, NumPy, SciPy |
| **ML** | Scikit-learn 1.3+, XGBoost 2.0+, LightGBM 4.0+ |
| **XAI** | SHAP 0.42+ (TreeExplainer, LinearExplainer, KernelExplainer) |
| **Database** | PostgreSQL 16 (Docker), SQLAlchemy 2.x, Alembic |
| **ORM Driver** | psycopg2-binary |
| **RAG** | ChromaDB 0.4+, Sentence Transformers 2.0+ (`all-MiniLM-L6-v2`) |
| **Document Parsing** | PyMuPDF 1.23+ |
| **PDF Generation** | ReportLab 4.0+ |
| **LLM** | Ollama (local, `gemma3:4b-it-q4_K_M`) + Groq (cloud fallback) |
| **Config** | pydantic-settings, python-dotenv |
| **HTTP Client** | httpx |
| **Model Persistence** | joblib |
| **Frontend** | Vanilla JavaScript SPA, CSS3 (glassmorphism, deep black + electric lime) |
| **Testing** | pytest 7.0+ |

---

## Database Schema

### PostgreSQL Tables (7 models, 4 migrations)

| Table | Purpose | Key Columns |
|-------|---------|-------------|
| `users` | User accounts | `id` (PK), `username`, `created_at` |
| `datasets` | Uploaded dataset metadata | `id`, `user_id`, `name`, `file_path`, `row_count`, `quality_score`, `status` |
| `dataset_versions` | Cleaning version history | `id`, `dataset_id` (FK), `version_number`, `pipeline_snapshot` |
| `experiments` | ML experiment records | `id`, `dataset_id` (FK), `model_type`, `metrics`, `params`, `feature_columns` |
| `model_metadata` | Trained model info | `id`, `experiment_id` (FK), `model_name`, `artifact_path`, `shap_global_path` |
| `decision_scenarios` | What-if scenarios | `id`, `dataset_id` (FK), `scenario_name`, `input_changes`, `prediction`, `risk_level` |
| `documents` | RAG document index | `id`, `filename`, `file_path`, `chunks_count`, `status` |

All IDs use `String(12)` UUIDs for collision resistance.

---

## Setup & Installation

### Prerequisites

- Python 3.12+
- Docker Desktop (for PostgreSQL)
- Git

### 1. Clone & Install

```bash
git clone <repo-url>
cd Datapilot

python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate    # Linux/Mac

pip install -r requirements.txt
```

### 2. Configure Environment

```bash
cp .env.example .env
```

Edit `.env` — defaults work for local development:

```env
DATABASE_URL=postgresql+psycopg2://datapilot:datapilot@localhost:5432/datapilot
OLLAMA_BASE_URL=http://localhost:11434/api/generate
OLLAMA_MODEL=gemma3:4b-it-q4_K_M
GROQ_API_KEY=                  # optional cloud fallback
```

### 3. Start PostgreSQL

```bash
docker run -d --name datapilot-pg `
  -e POSTGRES_USER=datapilot `
  -e POSTGRES_PASSWORD=datapilot `
  -e POSTGRES_DB=datapilot `
  -p 5432:5432 postgres:16-alpine
```

### 4. Run Migrations

```bash
alembic upgrade head
```

Applies 4 migrations: initial tables → model_metadata → decision_scenarios → documents.

### 5. Start Ollama (optional, for Copilot RAG)

```bash
ollama pull gemma3:4b-it-q4_K_M
ollama serve
```

### 6. Launch

```bash
python -m backend.main
```

Open **http://localhost:8000**

---

## API Documentation

**Base URL:** `http://localhost:8000/api`

### Datasets
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/data/samples` | List available sample datasets |
| POST | `/data/samples/{name}` | Load a built-in sample |
| POST | `/data/upload` | Upload CSV/Excel file |
| GET | `/data/{id}/eda` | Full auto-EDA |
| GET | `/data/{id}/columns` | Column information |
| GET | `/data/{id}/preview` | Row preview |

### Models
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/models/train` | Train a single model |
| POST | `/models/compare` | Train and compare multiple models |

### Experiments
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/experiments` | List all experiments |
| GET | `/experiments/{id}` | Get experiment details |
| DELETE | `/experiments/{id}` | Delete an experiment |

### Pipeline
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/pipeline/execute` | Execute preprocessing pipeline |

### Data Intelligence
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/validation/dataset/{id}` | Validate uploaded dataset |
| POST | `/validation/file` | Validate file on disk |
| POST | `/quality/dataset/{id}` | Quality assessment |
| POST | `/cleaning/dataset/{id}` | Clean dataset (versioned) |
| POST | `/profiling/dataset/{id}` | Column-level profiling |
| POST | `/eda/dataset/{id}` | Full EDA analysis |

### AutoML
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/automl/run` | Run AutoML pipeline |
| GET | `/automl/{run_id}` | Get AutoML results |

### Explainability
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/explainability/{model_id}/global` | Global SHAP explanation |
| POST | `/explainability/{model_id}/local` | Local SHAP explanation |

### Decision Intelligence
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/decision-intelligence/{model_id}/summary` | Decision summary |
| POST | `/decision-intelligence/{model_id}/predict` | Predict with context |
| POST | `/decision-intelligence/{model_id}/what-if` | What-if analysis |
| POST | `/decision-intelligence/{model_id}/scenarios` | Save scenario |
| POST | `/decision-intelligence/{model_id}/recommendations` | Get recommendations |
| GET | `/decision-intelligence/{model_id}/risk` | Risk assessment |

### Business Dashboard
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/business-dashboard/overview/{id}` | Business overview |
| GET | `/business-dashboard/health/{id}` | Health score |
| GET | `/business-dashboard/models/{id}` | Model performance |
| GET | `/business-dashboard/predictions/{id}/{model_id}` | Prediction insights |
| GET | `/business-dashboard/risk/{id}/{model_id}` | Risk analysis |
| GET | `/business-dashboard/drivers/{id}/{model_id}` | Feature drivers |
| GET | `/business-dashboard/recommendations/{id}/{model_id}` | Recommendations |
| GET | `/business-dashboard/decision/{id}` | Full decision package |
| GET | `/business-dashboard/executive/{id}` | Executive summary |
| GET | `/business-dashboard/status/{id}` | Decision status |

### Reports
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/reports/json/{id}` | Generate JSON report |
| GET | `/reports/pdf/{id}` | Generate + download PDF report |
| GET | `/reports/latest/{id}` | Download latest PDF report |

### AI Copilot
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/copilot/chat` | Chat with AI Copilot (RAG + context) |
| POST | `/copilot/documents` | Upload PDF for RAG indexing |
| GET | `/copilot/documents` | List indexed documents |
| DELETE | `/copilot/documents/{filename}` | Delete document from vector store |

### Dashboard & Health
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/dashboard/stats` | Dashboard overview statistics |
| GET | `/health` | Health check |

**Total: 46 endpoints across 16 routers**

---

## Testing

### Run Tests

```bash
python -m pytest tests/ -v
```

**Result:** 182 passed, 1 skipped (openpyxl), 0 failures

### Test Coverage

| Test File | Tests | What It Covers |
|-----------|-------|----------------|
| `test_data_engine.py` | EDA, transforms, samples | Core data processing |
| `test_ml_engine.py` | Training, evaluation, comparison | ML pipeline |
| `test_api_datasets.py` | Upload, samples, EDA, columns, preview | Dataset API |
| `test_api_models.py` | Train, compare, validation | Model API |
| `test_api_experiments.py` | CRUD operations | Experiment API |
| `test_api_pipeline.py` | Preprocessing pipeline | Pipeline API |
| `test_api_copilot.py` | Chat, documents, RAG | Copilot API |
| `test_validation.py` | File + DataFrame validation | Validation engine |
| `test_automl.py` | AutoML pipeline | AutoML engine |
| `test_xai.py` | Global + local explanations | XAI engine |
| `test_decision_intelligence.py` | Risk, what-if, scenarios | Decision engine |

---

## Security

| Measure | Implementation |
|---------|---------------|
| **Path Traversal** | `os.path.realpath()` check on file validation endpoint |
| **XSS** | HTML escaping in `renderMarkdown()` and `showToast()` (frontend) |
| **CORS** | Explicit localhost origins (not `*`) by default |
| **Error Leaking** | Exception details suppressed in copilot error responses |
| **UUID Collision** | 12-character UUIDs for all primary keys |
| **Input Validation** | File size limits, type checks, dataset existence checks |

---

## Demo Workflow

### 1. Upload & Explore Data
```
POST /api/data/samples/iris          → Load iris dataset
GET  /api/data/{id}/eda              → Full EDA analysis
GET  /api/data/{id}/columns          → Column information
GET  /api/data/{id}/preview          → Row preview
```

### 2. Validate & Clean
```
POST /api/validation/dataset/{id}    → Run validation
POST /api/quality/dataset/{id}       → Quality assessment
POST /api/cleaning/dataset/{id}      → Clean (auto-versions)
POST /api/profiling/dataset/{id}     → Column profiling
```

### 3. Train Models
```
POST /api/models/train               → Train single model
POST /api/models/compare             → Compare multiple models
GET  /api/experiments                → View experiment history
```

### 4. Explain & Decide
```
POST /api/explainability/{id}/global → SHAP global explanation
POST /api/explainability/{id}/local  → SHAP local explanation
GET  /api/decision-intelligence/{id}/summary → Decision summary
POST /api/decision-intelligence/{id}/what-if  → What-if analysis
```

### 5. Generate Reports
```
GET  /api/business-dashboard/overview/{id}   → Business overview
GET  /api/business-dashboard/executive/{id}  → Executive summary
GET  /api/reports/pdf/{id}                   → Download PDF report
```

### 6. AI Copilot
```
POST /api/copilot/documents          → Upload PDF for context
POST /api/copilot/chat               → Ask questions about your data
```

---

## Current Limitations

1. **In-memory DataFrames** — Loaded datasets lost on server restart; metadata survives in PostgreSQL
2. **Model objects** — Trained models stored in-memory; model artifacts serialized via joblib for persistence
3. **No authentication** — User model exists; JWT/login not implemented
4. **No background jobs** — All operations synchronous; large datasets block the request thread
5. **No Redis** — No caching layer; repeated queries hit the database directly
6. **Ollama required locally** — Copilot RAG needs Ollama running on the same machine
7. **PDF-only document ingestion** — RAG accepts only PDF files (via PyMuPDF)
8. **Vanilla JS frontend** — Functional SPA but not type-safe; React migration planned

---

## Future Improvements

| Phase | Feature |
|-------|---------|
| 1 | Redis caching + Celery background jobs |
| 2 | JWT authentication + user sessions |
| 3 | React + TypeScript + Tailwind frontend |
| 4 | Docker Compose (PostgreSQL + Ollama + App) |
| 5 | Time series forecasting |
| 6 | Multi-model ensemble predictions |
| 7 | LIME explanations alongside SHAP |
| 8 | Live streaming data ingestion |
| 9 | Role-based access control (RBAC) |
| 10 | CI/CD pipeline (GitHub Actions) |

---

## Contributing

1. Create a feature branch from `feature/datapilot-foundation`
2. Follow existing architecture patterns (routers → services → repositories → core engines)
3. Run `python -m pytest tests/ -v` before committing
4. Ensure all Python files pass `python -m py_compile` on affected files
5. Commit with descriptive messages
6. Open a pull request

---

## License

License: To be determined.
