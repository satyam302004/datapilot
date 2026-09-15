# DataPilot AI

**AI-Powered Data Intelligence & Business Decision Platform**

An evolving platform that merges the DataForge ML Experimentation Platform with expanded capabilities for data intelligence, explainable AI, and business decision support.

---

## Overview

DataPilot AI is being built by merging three components:

1. **DataForge** — ML Experimentation Platform (cloned from [Alphabeast1707/ML-Experimentation-Platform](https://github.com/Alphabeast1707/ML-Experimentation-Platform))
2. **DataPilot AI architecture** — planned expansion with database persistence, data intelligence pipeline, decision intelligence, and reporting
3. **CLEANchatbot** — existing RAG chatbot (available at `D:\Programming\Projects\CLEANchatbot`, not yet integrated)

**Current state:** The DataForge backend has been modularized into a structured FastAPI project, and PostgreSQL persistence has been added. The CLEANchatbot integration, React frontend migration, and advanced features are planned for future phases.

---

## Current Status

| Component | Status | Notes |
|---|---|---|
| FastAPI Backend | **Complete** | Modularized with routers, services, repositories |
| PostgreSQL Persistence | **Complete** | SQLAlchemy 2.x + Alembic migrations |
| Dataset Persistence | **Complete** | Metadata in PostgreSQL, DataFrames cached in-memory |
| Experiment Persistence | **Complete** | Full experiment records in PostgreSQL |
| Data Validation | Not Started | Planned Phase 3 |
| Data Quality Assessment | **Partial** | Quality score exists in DataProcessor; no dedicated pipeline |
| EDA | **Complete** | Full auto-EDA with distributions, correlations, outliers |
| Data Profiling | **Complete** | Column stats, types, distributions via DataProcessor |
| Data Cleaning | **Partial** | Pipeline supports fill/drop/encode/scale; no automated cleaning |
| AutoML | Not Started | Planned Phase 5 |
| Model Training | **Complete** | 10+ models: RF, XGBoost, LightGBM, SVM, KNN, etc. |
| Model Evaluation | **Complete** | Accuracy, F1, precision, recall, AUC-ROC, confusion matrix, cross-validation |
| Experiment Tracking | **Complete** | Auto-logged with metrics, params, timestamps (PostgreSQL) |
| Explainable AI | Not Started | Planned Phase 7 |
| Decision Intelligence | Not Started | Planned Phase 8 |
| AI Copilot | **Partial** | Groq LLM (Llama 3.3 70B) + rule-based fallback; no RAG, no conversation persistence |
| CLEANchatbot RAG | Not Integrated | Available at `D:\Programming\Projects\CLEANchatbot`; planned Phase 9 |
| Reports (PDF/PPT) | Not Started | Planned Phase 10 |
| React Frontend | Not Started | Planned Phase 11 |
| Redis | Not Started | Planned Phase 12 |
| Background Jobs | Not Started | Planned Phase 12 |
| Authentication | Not Started | User model exists; JWT/login not implemented |
| Docker Deployment | Not Started | Planned Phase 14 |
| Testing | Not Started | No test suite; manual verification only |

---

## Architecture

### Current Implementation

```
                    ┌─────────────────────────┐
                    │   Vanilla JS Frontend    │
                    │   (DataForge SPA)        │
                    │   Hash-based routing     │
                    └──────────┬──────────────┘
                               │ HTTP
                    ┌──────────▼──────────────┐
                    │     FastAPI Backend      │
                    │  (backend/main.py)       │
                    ├──────────────────────────┤
                    │  API v1 Routers          │
                    │  /api/data/*             │
                    │  /api/models/*           │
                    │  /api/experiments/*      │
                    │  /api/pipeline/*         │
                    │  /api/copilot/*          │
                    │  /api/dashboard/*        │
                    ├──────────────────────────┤
                    │  Services Layer          │
                    │  dataset_service.py      │
                    │  experiment_service.py   │
                    ├──────────────────────────┤
                    │  Repositories            │
                    │  dataset_repo.py         │
                    │  experiment_repo.py      │
                    ├──────────────────────────┤
                    │  Core Engines            │
                    │  DataProcessor           │
                    │  MLEngine                │
                    │  ExperimentTracker       │
                    │  AICopilot (Groq LLM)    │
                    └─────┬──────────┬─────────┘
                          │          │
              ┌───────────▼──┐  ┌────▼────────────┐
              │  PostgreSQL  │  │  In-Memory Store │
              │  (datasets,  │  │  (DataFrames,    │
              │  experiments,│  │   model objects)  │
              │  users)      │  │                  │
              └──────────────┘  └──────────────────┘
```

### Target Architecture (DFD)

```
┌──────────────────────────────────────────────────────────────┐
│                    1.0 USER INTERFACE                        │
│  Dashboard | Upload | Analytics | AutoML | AI Copilot | Rpt │
├──────────────────────────────────────────────────────────────┤
│                    2.0 FASTAPI BACKEND                        │
│  Auth | Dataset | ML | Report | AI | User | Admin API        │
├──────────────┬───────────────────┬───────────────────────────┤
│ D1 PostgreSQL│   D2 File Storage │     D3 Redis Cache        │
│ Users        │   CSV/Excel       │     Sessions              │
│ Datasets     │   Reports         │     Background Tasks      │
│ Models       │   Trained Models  │     API Cache             │
│ Reports      │   SHAP Images     │                           │
│ Chat History │                   │                           │
├──────────────┴───────────────────┴───────────────────────────┤
│              DATA INTELLIGENCE PIPELINE                       │
│  3.0 Validation → 4.0 Quality → 5.0 Cleaning → 6.0 Profiling│
│  7.0 EDA → 8.0 AutoML → 9.0 Evaluation → 10.0 XAI          │
│  11.0 Decision Intelligence                                  │
├──────────────────────────────────────────────────────────────┤
│  12.0 AI COPILOT (LLM + RAG)  │  13.0 REPORT GENERATOR     │
├──────────────────────────────────────────────────────────────┤
│  14.0 BUSINESS DECISION DASHBOARD                            │
│  KPIs | Insights | Recommendations | Forecasts | What-If    │
├──────────────────────────────────────────────────────────────┤
│  15.0 BUSINESS DECISIONS                                     │
│  Strategic Planning | Resource Allocation | Risk Mitigation  │
└──────────────────────────────────────────────────────────────┘
```

---

## Data Intelligence Pipeline

```
3.0 Validation    [NOT STARTED]
    ↓
4.0 Quality       [PARTIAL - basic quality score exists]
    ↓
5.0 Cleaning      [PARTIAL - pipeline steps available]
    ↓
6.0 Profiling     [COMPLETE - column stats, types, distributions]
    ↓
7.0 EDA           [COMPLETE - full auto-EDA]
    ↓
8.0 AutoML        [NOT STARTED]
    ↓
9.0 Evaluation    [COMPLETE - metrics, comparison, cross-validation]
    ↓
10.0 XAI          [NOT STARTED]
    ↓
11.0 Decision Int [NOT STARTED]
    ↓
12.0 AI Copilot   [PARTIAL - LLM + fallback, no RAG]
    ↓
13.0 Reports      [NOT STARTED]
    ↓
14.0 Dashboard    [PARTIAL - stats only, no business decisions]
```

---

## Features

### Currently Available

- **Dataset Upload** — CSV/Excel upload with automatic parsing
- **Sample Datasets** — Iris, Wine, Breast Cancer, Diabetes, Titanic (built-in)
- **Data Preview** — Row preview with configurable count
- **Column Information** — Types, missing values, unique counts, statistics
- **Auto-EDA** — Overview, distributions, correlations, missing value patterns, outlier detection
- **Data Quality Score** — 0-100 score based on missing values, duplicates, constant columns
- **Preprocessing Pipeline** — Drop missing, fill (mean/median/mode), encode labels, scale (standard/minmax), remove outliers
- **Model Training** — 10+ algorithms with configurable hyperparameters
- **Model Comparison** — Side-by-side comparison with auto-ranking
- **Experiment Tracking** — Auto-logged experiments with metrics, params, timestamps
- **AI Copilot** — Groq-powered LLM with dataset context awareness and rule-based fallback
- **Dashboard** — Real-time stats, recent experiments, best accuracy
- **PostgreSQL Persistence** — Datasets, experiments, and metadata survive server restarts

### Planned

See the [Development Roadmap](#development-roadmap) below for the full list of planned features.

---

## Technology Stack

### Current

| Layer | Technology |
|-------|-----------|
| **Language** | Python 3.9+ |
| **Backend** | FastAPI, Uvicorn |
| **Data** | Pandas, NumPy, SciPy |
| **ML** | Scikit-learn, XGBoost, LightGBM |
| **Database** | PostgreSQL 16 (Docker), SQLAlchemy 2.x, Alembic |
| **AI/LLM** | Groq API (Llama 3.3 70B Versatile) |
| **HTTP Client** | httpx |
| **Config** | pydantic-settings, python-dotenv |
| **Frontend** | Vanilla JavaScript SPA, CSS3 design system |

### Planned

| Layer | Technology |
|-------|-----------|
| **Cache** | Redis |
| **Task Queue** | Celery |
| **RAG** | ChromaDB, Sentence Transformers |
| **Local LLM** | Ollama |
| **Frontend** | React + TypeScript + Tailwind CSS |
| **Reports** | ReportLab (PDF), python-pptx |
| **XAI** | SHAP, LIME |
| **Deployment** | Docker Compose, Nginx |

---

## Project Structure

```
Datapilot/
├── backend/
│   ├── __init__.py
│   ├── main.py                      # FastAPI app factory, CORS, static files, health
│   ├── config.py                    # pydantic-settings centralized config
│   ├── stores.py                    # Shared in-memory state (DataFrames, engine singletons)
│   ├── api/
│   │   └── v1/
│   │       ├── __init__.py
│   │       ├── router.py            # Aggregates all v1 sub-routers
│   │       ├── datasets.py          # Upload, samples, EDA, columns, preview
│   │       ├── models.py            # Train, compare
│   │       ├── experiments.py       # List, get, delete
│   │       ├── pipeline.py          # Execute preprocessing pipeline
│   │       ├── copilot.py           # AI Copilot chat
│   │       └── dashboard.py         # Dashboard stats
│   ├── core/
│   │   ├── __init__.py
│   │   ├── data_processor.py        # EDA, transforms, sample datasets (DataForge)
│   │   ├── ml_engine.py             # 10+ ML models, metrics, comparison (DataForge)
│   │   ├── experiment_tracker.py    # Original in-memory tracker (DataForge, superseded by DB)
│   │   └── ai_copilot.py            # Groq LLM + rule-based fallback (DataForge)
│   ├── db/
│   │   ├── __init__.py
│   │   ├── session.py               # SQLAlchemy engine, sessionmaker, Base, get_db
│   │   ├── models.py                # User, Dataset, DatasetVersion, Experiment ORM
│   │   └── repositories/
│   │       ├── __init__.py
│   │       ├── dataset_repo.py      # Dataset CRUD
│   │       └── experiment_repo.py   # Experiment CRUD
│   ├── services/
│   │   ├── __init__.py
│   │   ├── dataset_service.py       # Dataset orchestration (DB + in-memory)
│   │   └── experiment_service.py    # Experiment orchestration (DB-backed)
│   ├── models/                      # (empty, reserved for Pydantic schemas)
│   ├── schemas/                     # (empty, reserved for Pydantic schemas)
│   ├── ml/                          # (empty, reserved for future ML utilities)
│   ├── rag/                         # (empty, reserved for future RAG integration)
│   ├── workers/                     # (empty, reserved for future background jobs)
│   ├── storage/                     # (empty, reserved for future file storage)
│   └── scripts/                     # (empty, reserved for future scripts)
├── frontend/
│   ├── index.html                   # SPA shell with navigation
│   ├── css/
│   │   ├── globals.css              # Design tokens, typography
│   │   ├── components.css           # UI component styles
│   │   └── animations.css           # Keyframe animations
│   └── js/
│       ├── app.js                   # SPA router & navigation
│       ├── api.js                   # API client layer
│       ├── utils.js                 # Shared utilities & state
│       └── pages/
│           ├── dashboard.js         # Stats, quick actions
│           ├── data.js              # Upload, EDA, preview
│           ├── pipeline.js          # Preprocessing pipeline
│           ├── arena.js             # Model training & comparison
│           ├── experiments.js       # Experiment log
│           └── copilot.js           # AI chat interface
├── alembic/
│   ├── env.py                       # Alembic config (reads DATABASE_URL from config)
│   ├── script.py.mako
│   └── versions/
│       └── fe41ecf2da7c_initial_tables.py  # Creates users, datasets, dataset_versions, experiments
├── alembic.ini                      # Alembic configuration
├── docs/
│   └── screenshots/
├── sample_data/                     # (empty, samples loaded from sklearn at runtime)
├── uploads/                         # Uploaded dataset files (gitignored)
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

---

## Database

### Current Tables (PostgreSQL)

**users**
| Column | Type | Notes |
|--------|------|-------|
| id | VARCHAR(8) | PK, auto-generated |
| username | VARCHAR(64) | UNIQUE, NOT NULL |
| created_at | TIMESTAMPTZ | Default now |

**datasets**
| Column | Type | Notes |
|--------|------|-------|
| id | VARCHAR(8) | PK |
| user_id | VARCHAR(8) | FK → users.id, nullable |
| name | VARCHAR(256) | NOT NULL |
| file_path | VARCHAR(1024) | Path to uploaded file |
| file_name | VARCHAR(256) | Original filename |
| file_size | INTEGER | Bytes |
| file_type | VARCHAR(32) | csv, xlsx, etc. |
| row_count | INTEGER | |
| column_count | INTEGER | |
| description | TEXT | |
| quality_score | FLOAT | 0-100 |
| status | VARCHAR(32) | Default "active" |
| metadata | JSON | Quick stats snapshot |
| created_at | TIMESTAMPTZ | |
| updated_at | TIMESTAMPTZ | |

**dataset_versions**
| Column | Type | Notes |
|--------|------|-------|
| id | VARCHAR(8) | PK |
| dataset_id | VARCHAR(8) | FK → datasets.id, CASCADE |
| version_number | INTEGER | |
| file_path | VARCHAR(1024) | |
| row_count | INTEGER | |
| column_count | INTEGER | |
| change_description | TEXT | |
| pipeline_snapshot | JSON | |
| created_at | TIMESTAMPTZ | |

**experiments**
| Column | Type | Notes |
|--------|------|-------|
| id | VARCHAR(8) | PK |
| user_id | VARCHAR(8) | FK → users.id, nullable |
| dataset_id | VARCHAR(8) | FK → datasets.id, nullable |
| model_id | VARCHAR(8) | Links to in-memory trained_models |
| dataset_name | VARCHAR(256) | |
| model_type | VARCHAR(64) | NOT NULL |
| problem_type | VARCHAR(32) | classification/regression |
| metrics | JSON | accuracy, f1, precision, recall, etc. |
| params | JSON | Hyperparameters |
| feature_columns | JSON | List of feature names |
| target_column | VARCHAR(256) | |
| tags | JSON | Default [] |
| notes | TEXT | |
| created_at | TIMESTAMPTZ | |

### Planned Future Tables

- `reports` — Generated report metadata
- `chat_history` — Copilot conversation logs
- `model_artifacts` — File references to stored model binaries
- `business_insights` — Decision Intelligence outputs
- `forecasts` — Time series forecast results
- `whatif_scenarios` — What-if analysis results

---

## API

### Current Endpoints

| Method | Path | Description | Status |
|--------|------|-------------|--------|
| GET | `/health` | Health check | Complete |
| GET | `/` | Serve frontend SPA | Complete |
| GET | `/api/data/samples` | List available sample datasets | Complete |
| POST | `/api/data/samples/{name}` | Load a built-in sample dataset | Complete |
| POST | `/api/data/upload` | Upload CSV/Excel file | Complete |
| GET | `/api/data/{id}/eda` | Full auto-EDA | Complete |
| GET | `/api/data/{id}/columns` | Column information | Complete |
| GET | `/api/data/{id}/preview` | Row preview | Complete |
| POST | `/api/pipeline/execute` | Execute preprocessing pipeline | Complete |
| POST | `/api/models/train` | Train a model | Complete |
| POST | `/api/models/compare` | Train and compare multiple models | Complete |
| GET | `/api/experiments` | List all experiments | Complete |
| GET | `/api/experiments/{id}` | Get experiment details | Complete |
| DELETE | `/api/experiments/{id}` | Delete an experiment | Complete |
| GET | `/api/dashboard/stats` | Dashboard overview statistics | Complete |
| POST | `/api/copilot/chat` | AI Copilot chat | Complete |

### Planned Endpoints

- `POST /api/auth/register` — User registration
- `POST /api/auth/login` — User login (JWT)
- `GET /api/auth/me` — Current user profile
- `POST /api/data/{id}/validate` — Data validation
- `POST /api/data/{id}/clean` — Automated data cleaning
- `POST /api/automl/run` — AutoML pipeline
- `POST /api/xai/explain` — Model explanation (SHAP/LIME)
- `POST /api/decisions/analyze` — Business decision analysis
- `GET /api/reports` — List generated reports
- `POST /api/reports/generate` — Generate report (PDF/PPT/CSV)
- `POST /api/copilot/rag/chat` — RAG-aware copilot chat

---

## AI Copilot

### Current (DataForge)

| Aspect | Implementation |
|--------|---------------|
| **LLM Provider** | Groq API |
| **Model** | Llama 3.3 70B Versatile |
| **Fallback** | Rule-based pattern matching |
| **Dataset Context** | Yes — stats, column info, sample rows |
| **Experiment Context** | Yes — recent experiment metrics |
| **RAG Support** | No |
| **Conversation Persistence** | No (stateless per request) |
| **Grounding** | No external document grounding |
| **Source Citations** | No |

### Target (DataPilot)

| Aspect | Target |
|--------|--------|
| **LLM Provider** | Ollama (local) + Groq (cloud fallback) |
| **Model** | Llama 3.3 / configurable |
| **Fallback** | Rule-based + local LLM |
| **Dataset Context** | Yes + schema-aware |
| **Experiment Context** | Yes + comparison-aware |
| **RAG Support** | ChromaDB + Sentence Transformers |
| **Conversation Persistence** | PostgreSQL chat history |
| **Grounding** | Document-grounded via CLEANchatbot RAG |
| **Source Citations** | Yes, with document references |

---

## Frontend

| Aspect | Current |
|--------|---------|
| **Framework** | Vanilla JavaScript SPA |
| **Routing** | Hash-based (`#dashboard`, `#data`, etc.) |
| **Pages** | Dashboard, Data Explorer, Pipeline, Arena, Experiments, AI Copilot |
| **API Client** | Custom `API` object in `api.js` |
| **Styling** | CSS3 with design tokens, glassmorphism, deep black + electric lime theme |
| **Mobile** | Responsive with mobile nav toggle |

**Target frontend:** React + TypeScript + Tailwind CSS (Planned Phase 11)

**Migration status:** Not started. The current DataForge frontend is fully functional and will be replaced in a future phase.

---

## Development Roadmap

| Phase | Name | Status |
|-------|------|--------|
| Phase 0 | Foundation (project structure, config) | **DONE** |
| Phase 1 | FastAPI backend modularization | **DONE** |
| Phase 2 | PostgreSQL persistence | **DONE** (code complete, needs runtime restart test) |
| Phase 3 | Data Validation & Quality | NEXT |
| Phase 4 | Cleaning / Profiling / EDA | PLANNED |
| Phase 5 | AutoML Engine | PLANNED |
| Phase 6 | Experiment Tracking Enhancements | PLANNED |
| Phase 7 | Explainable AI (SHAP/LIME) | PLANNED |
| Phase 8 | Decision Intelligence Engine | PLANNED |
| Phase 9 | CLEANchatbot / RAG Integration | PLANNED |
| Phase 10 | Report Generator (PDF/PPT) | PLANNED |
| Phase 11 | React Frontend Migration | PLANNED |
| Phase 12 | Redis / Background Jobs | PLANNED |
| Phase 13 | Testing Suite | PLANNED |
| Phase 14 | Docker Deployment & CI/CD | PLANNED |

---

## Installation

### Prerequisites

- Python 3.9+
- PostgreSQL 16+ (or Docker)
- Git

### Setup

```bash
git clone <repo-url>
cd Datapilot

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your DATABASE_URL and optional GROQ_API_KEY
```

### Database Setup

```bash
# Start PostgreSQL (Docker)
docker run -d --name datapilot-pg \
  -e POSTGRES_USER=datapilot \
  -e POSTGRES_PASSWORD=datapilot \
  -e POSTGRES_DB=datapilot \
  -p 5432:5432 postgres:16-alpine

# Run migrations
alembic upgrade head
```

### Running

```bash
python -m backend.main
```

Open **http://localhost:8000**

---

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `APP_NAME` | DataPilot AI | Application name |
| `APP_VERSION` | 3.0.0 | Application version |
| `DEBUG` | false | Enable debug mode |
| `HOST` | 0.0.0.0 | Server host |
| `PORT` | 8000 | Server port |
| `CORS_ORIGINS` | * | Comma-separated allowed origins |
| `DATABASE_URL` | postgresql+psycopg2://datapilot:datapilot@localhost:5432/datapilot | PostgreSQL connection string |
| `GROQ_API_KEY` | (empty) | Groq API key for AI Copilot (optional) |

---

## Testing

**No automated test suite exists yet.** Phase 13 will add comprehensive testing.

### Manual Verification

The following endpoints have been manually verified:

- `GET /health` — returns status OK
- `POST /api/data/samples/iris` — loads iris dataset
- `GET /api/data/{id}/preview` — returns row preview
- `GET /api/data/{id}/columns` — returns column info
- `GET /api/data/{id}/eda` — returns full EDA
- `POST /api/pipeline/execute` — executes preprocessing
- `POST /api/models/train` — trains model, returns metrics
- `POST /api/models/compare` — compares multiple models
- `GET /api/experiments` — lists experiments
- `GET /api/experiments/{id}` — returns experiment details
- `DELETE /api/experiments/{id}` — deletes experiment
- `GET /api/dashboard/stats` — returns dashboard statistics
- `POST /api/copilot/chat` — returns AI response

### Static Checks

All 22 Python files pass `py_compile` syntax verification.

---

## Known Issues

1. **DataFrame persistence** — Dataset DataFrames are cached in-memory and lost on server restart. Metadata survives in PostgreSQL. Future enhancement: load from file on access.
2. **Model objects** — Trained model objects are stored in-memory (`trained_models` dict). Future enhancement: serialize to filesystem with joblib.
3. **No automated tests** — Manual verification only.
4. **CLEANchatbot not integrated** — RAG capabilities not connected.
5. **Frontend is DataForge branded** — Title and navigation still say "DataForge" instead of "DataPilot AI".

---

## Future Vision

DataPilot AI aims to be a comprehensive data intelligence platform that:

- Accepts raw business data and guides users through the entire analytics pipeline
- Automatically validates, profiles, and cleans data
- Trains and evaluates ML models with AutoML capabilities
- Provides explainable AI insights (SHAP/LIME) for every model
- Generates business decisions, forecasts, and what-if analyses
- Offers a conversational AI copilot grounded in the user's actual data and documents
- Produces professional reports (PDF, PowerPoint, CSV)
- Manages everything through a modern React dashboard with real-time updates

---

## Contributing

1. Create a feature branch from `feature/datapilot-foundation`
2. Make changes following the existing architecture patterns
3. Ensure all Python files pass `python -m py_compile` on affected files
4. Commit with descriptive messages
5. Open a pull request

---

## License

License: To be determined.
