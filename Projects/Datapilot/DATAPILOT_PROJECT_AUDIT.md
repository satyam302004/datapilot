# DATA PILOT AI — COMPLETE PROJECT UNDERSTANDING & ARCHITECTURE AUDIT

**Read-only audit. Codebase inspected as source of truth. No files were modified, no persistent servers started.**

---

## 0. Repository Discovery

| Command | Result |
|---|---|
| `git status` | Monorepo `D:\Programming` on branch `feature/datapilot-foundation`; project files clean (untracked items are outside the project: `Projects/CLEANchatbot/`, `Ollama/`, etc.) |
| `git branch --show-current` | `feature/datapilot-foundation` |
| `git remote -v` | `origin → https://github.com/satyam302004/datapilot.git` (fetch + push) |
| `git log --oneline -20` | HEAD = `54e548f chore: remove root .gitignore, README.md, SETUP_GUIDE_Satyam.md from tracking`; history: `233cd85 test: 34-endpoint integration suite` → `b5c51b1 docs: rewrite README` → `12d2724 feat: merge V2 improvements` → `fc15fc7 fix: copilot error handling` → `942bfba fix: critical security vulnerabilities` → `7823fb1 feat: Block 5 Business Dashboard + Reports` → … → `2e1045f test: data intelligence pipeline tests` |
| `git ls-files` (project) | **121 tracked files**; no `.db`, `.log`, `__pycache__`, `.pytest_cache`, `.playwright-mcp` tracked |
| `git check-ignore .env` | `.env` **is ignored** ✓ |

**Project root:** `D:\Programming\Projects\Datapilot` (the GitHub repo contains this directory flattened to its root).

### Repository tree (noise excluded)

```
Datapilot/
├── .env, .env.example, .gitignore, alembic.ini, README.md, requirements.txt
├── alembic/                    (env.py + 5 versions/)
├── backend/                    (75 .py files)
│   ├── main.py, config.py, stores.py
│   ├── api/v1/                 (16 routers + router.py)
│   ├── core/                   (14 engines + rag/ subpackage)
│   ├── db/                     (session, models, document_model, repositories/)
│   ├── services/               (14 services)
│   └── {ml,models,rag,schemas,scripts,storage,workers}/  ← EMPTY (__init__.py only)
├── frontend/                   (13 files: index.html, js/ (8), css/ (3))
├── tests/                      (14 .py: conftest + 12 test files + __init__)
├── test_integration.py
├── alembic/versions/           (5 migrations)
├── sample_data/retail_sales.csv (98 KB)
├── uploads/                    (runtime: 1 CSV — gitignored)
├── storage/                    (runtime: models/, reports/, shap/, vectorstore/ — gitignored)
├── docs/screenshots/           (4 PNGs)
└── scripts/merge_retail_sales.py
```

**Absent:** Dockerfile, docker-compose, notebooks (`.ipynb` = 0), `package.json`, any build config, Redis references (0), CI/CD config.

---

## 1. Project Identity

| Attribute | Derived from implementation |
|---|---|
| Name | **DataPilot AI** (`backend/config.py:14`, `APP_VERSION = "3.0.0"`) |
| Purpose | End-to-end "data → decision" platform: upload CSV → inspect/clean → train/compare ML models → explain → derive business risk/recommendations → PDF report + ask questions of PDF documents via RAG copilot |
| Target users | Data analysts / business decision-makers (single-user local tool — **no auth exists**) |
| Main workflow | upload → validate/quality/clean/profile/EDA → train/AutoML → evaluate → XAI → decision intelligence → business dashboard → report; plus PDF → copilot chat |
| Maturity | **Functional MVP / prototype.** 46 API endpoints, 182 unit/API tests green, 6-page SPA — but zero authentication, heavy in-memory state, 35 of 46 endpoints have no frontend |
| Frontend | Vanilla JS hash-router SPA (`frontend/`), no framework, no build system |
| Backend | FastAPI + Python 3.12 (`backend/main.py`) |
| Database | PostgreSQL via SQLAlchemy 2.0, **automatic SQLite fallback** (`backend/db/session.py:24` → `datapilot_fallback.db`) |
| AI stack | Ollama (`gemma3:4b-it-q4_K_M`), optional Groq (`GROQ_API_KEY`), httpx |
| ML stack | scikit-learn, XGBoost, LightGBM (optional imports), SHAP, joblib |
| RAG stack | PyMuPDF → chunker → sentence-transformers `all-MiniLM-L6-v2` → ChromaDB → Ollama |

---

## 2. Complete Architecture

```mermaid
flowchart TD
    subgraph Frontend["Frontend — Vanilla JS SPA (frontend/)"]
        UI["index.html + hash router (js/app.js)<br/>6 pages: dashboard, data, pipeline,<br/>arena, experiments, copilot<br/>API layer js/api.js (same-origin, no auth)"]
    end

    UI -- "HTTP /api/* (11 of 46 endpoints used)" --> MAIN

    subgraph Backend["FastAPI (backend/main.py)"]
        MAIN["main.py — CORS, lifespan create_all,<br/>serves / and /static, /health"]
        R["api/v1/router.py — 16 routers, 46 endpoints<br/>mounted at /api"]
        SVC["services/ — 14 service modules"]
        CORE["core/ engines"]
    end

    MAIN --> R --> SVC --> CORE

    subgraph State["State & Storage"]
        MEM["In-memory (backend/stores.py)<br/>datasets dict: DataFrame + metadata<br/>trained_models dict: estimators<br/>LOST ON RESTART"]
        DB[("PostgreSQL / SQLite fallback<br/>7 tables via SQLAlchemy + Alembic<br/>users, datasets, dataset_versions,<br/>experiments, model_metadata,<br/>decision_scenarios, documents")]
        FS[("Filesystem<br/>uploads/ raw CSVs<br/>storage/models/{ds}/{exp}.joblib<br/>storage/shap/*.json<br/>storage/reports/*.pdf")]
        VEC[("Chroma PersistentClient<br/>storage/vectorstore<br/>collection: datapilot_docs")]
        OLL[("Ollama :11434<br/>gemma3:4b-it-q4_K_M")]
    end

    CORE --> MEM
    SVC --> DB
    SVC --> FS
    SVC --> VEC
    CORE -- "rag/generator.py httpx 60s" --> OLL
```

**Request flow:** `frontend/js/api.js` → `POST/GET /api/...` → `backend/main.py` (CORS only middleware) → `api/v1/router.py` prefixes → route handler → `services/*` (DB sessions via `Depends(get_db)`) → `core/*` engines → returns dict. DataFrames live only in `stores.datasets` (module-level dict, `backend/stores.py:14`).

---

## 3. Frontend Audit

- **Framework:** Vanilla JavaScript (no React/Vue — verified: no `package.json`/bundler anywhere).
- **Build system:** none; raw `<script>` tags with `?v=3` cache-busting (`index.html:90-98`).
- **Routing:** hash SPA in `js/app.js:5-12` (`#dashboard` default, `#data`, `#pipeline`, `#arena`, `#experiments`, `#copilot`).
- **State:** global mutable `AppState` (`js/utils.js:6-12`) + module arrays (`pipelineSteps`, `selectedModels`, `chatHistory`) — resets on reload.
- **API layer:** `js/api.js` — `baseUrl ''` (same-origin), generic `request()` + 14 wrappers, no auth headers, no timeouts. Unused wrappers: `trainModel`, `getExperiment`.
- **Charts:** no library — hand-rolled CSS bars (`utils.js:157`), SVG ring (`utils.js:107`), DOM histogram (`data.js:327`).
- **Styling:** custom CSS (`globals.css`, `components.css`, `animations.css`), no framework.

### Pages

| Page | Purpose | Key UI | Endpoints used | Status | Limitations |
|---|---|---|---|---|---|
| `dashboard.js` | Landing stats | 4 stat cards, recent experiments | `GET /api/dashboard/stats` | WIRED | errors only `console.error`; no charts; recent list capped 5 |
| `data.js` | Upload/samples, EDA, preview | dropzone, sample cards, EDA cards | `POST /api/data/upload`, `GET /api/data/samples`, `POST /api/data/samples/{name}`, `GET /api/data/{id}/eda`, `GET /api/data/{id}/preview` | WIRED | preview fixed 30 rows; EDA/preview **500 after restart** (in-memory lookup); dropzone text says "CSV" but accepts xlsx |
| `pipeline.js` | Build preprocessing chain | 8 step cards, execute btn | `POST /api/pipeline/execute` | WIRED | steps hardcoded, no per-step params; backend has 10 transforms (2 unexposed: `fill_missing_mean`, `drop_columns` partially) |
| `arena.js` | Multi-model train/compare | target/problem selects, 10 model cards, leaderboard, confusion matrix | `GET /api/data/{id}/columns`, `POST /api/models/compare` | WIRED | shows classification-only models for regression; single `POST /api/models/train` unreachable from UI |
| `experiments.js` | List runs | table, detail modal, delete | `GET /api/experiments`, `DELETE /api/experiments/{id}` | WIRED | modal reads AppState cache, never calls `GET /api/experiments/{id}`; no filters |
| `copilot.js` | Chat | chat bubbles, suggestion chips | `POST /api/copilot/chat` | PARTIAL | **`chatHistory` never sent** → backend history always empty; no doc-upload UI; no streaming |

### Frontend ↔ Backend gap
- **11 of 46 API endpoints are called.** The other **35 have no UI**: all validation, quality, cleaning, profiling, EDA-POST, AutoML, explainability, decision-intelligence (6), business-dashboard (10), reports (3), copilot documents (3), `GET /health`, `POST /api/models/train`, `GET /api/experiments/{id}`.
- No frontend calls to nonexistent endpoints (all resolve) ✓.
- **Report download: no UI exists at all** (`GET /api/reports/pdf/...` unreachable).
- Dead code: `api.js:50,55` unused wrappers; `app.js:46-49` legacy shim duplicated at `utils.js:90`; hardcoded 100ms render delay `app.js:34`.

---

## 4. Backend Audit

| File | Purpose | Key contents | Used by | Status |
|---|---|---|---|---|
| `main.py` | App factory | lifespan `create_all`, CORS, mounts `/api` router, `/static`, `GET /`, `GET /health` | uvicorn | Live |
| `config.py` | `pydantic-settings` Settings | 20 settings; creates `uploads/`, `sample_data/`, `storage/` on import | everywhere | Live; deprecated class-`Config` (Pydantic V3 warning) |
| `stores.py` | Shared singletons | `datasets{}`, `trained_models{}`, `data_processor`, `ml_engine`, `experiment_tracker` | all routes | Live; **`experiment_tracker` never called (dead)** |
| `api/v1/router.py` | Aggregates 16 routers | prefixes below | main.py | Live |
| `core/data_processor.py` (390 L) | Load/EDA/transforms | samples, `auto_clean`, `get_quick_stats`, `full_eda`, `apply_transform` (10 actions), scaling | services, stores | Live |
| `core/validation.py` | File/dataframe validation | 8 checks (§8) | `api/v1/validation.py` only | **Not wired to upload** |
| `core/quality.py` | Health scoring | scoring formula (§8) | quality route, business service | Live |
| `core/ml_engine.py` (328 L) | Training | `CLASSIFIERS`/`REGRESSORS` registries, `_prepare_data`, `train_model`, metrics | models/automl routes | Live |
| `core/automl_engine.py` | AutoML | `detect_problem`, `run_automl`, rank | automl_service | Live; **no tuning** |
| `core/evaluation_engine.py` | Metrics | classification 5 + regression 4 metrics, confusion matrix, report | ml/automl | Live |
| `core/xai_engine.py` | SHAP | Tree/Linear/Kernel explainers, global/local | xai_service | Live; XGB/LGBM unsupported |
| `core/model_storage.py` | joblib save/load/delete | `storage/models/{dataset_id}/{experiment_id}.joblib` | automl_service, decision_service | Live |
| `core/experiment_tracker.py` | In-memory experiment dict | log/get/delete | **nobody** | **DEAD** |
| `core/preflight.py` | Pre-train checks | 10 advisory checks | models routes | Live; `auto_exclude` ignored |
| `core/decision_engine.py` | Risk/what-if | risk score formula, insights, what-if, scenarios | decision_service | Live |
| `core/recommendation_engine.py` | 5 rec types | RISK/FEATURE/CONFIDENCE/OUTLIER/MODEL | decision_service | Live |
| `core/serialization.py` | `json_safe()` | numpy→JSON converter | decision, explainability routes | Live |
| `core/ai_copilot.py` | Groq + rule fallback | `GROQ_API_KEY` Bearer call, rule-based advice | `copilot.py:86-94` (2nd-stage fallback only) | Rarely reachable |
| `core/copilot_context.py` | Context builders | dataset/EDA/model/XAI/decision snippets | rag_service | Live |
| `core/query_router.py` | Keyword classifier | multi-label DOCUMENT/DATASET/EDA/MODEL/XAI/DECISION | rag_service | Live |
| `core/rag/{processor,embedder,retriever,generator}.py` | CLEANchatbot-derived RAG | §17 | rag_service | Live |
| `services/*` (14) | Orchestration + DB writes | dataset, cleaning, profiling, eda, automl, evaluation(**dead**), experiment, xai, decision, business_decision, report, rag | routes | 13 live, `evaluation_service.py` **dead** |
| `db/session.py` | Engine + `get_db` | PG ping → SQLite fallback | everywhere | Live |
| `db/models.py` + `document_model.py` | 7 tables | §8 | repos/services | 4 of 7 tables ever written |
| `db/repositories/*` (5) | Data access | §8 | services | `decision_repo`, `document_repo` **fully dead** |
| `backend/{ml,models,rag,schemas,scripts,storage,workers}/` | — | `__init__.py` only | nobody | **Empty placeholder packages** |

---

## 5. API Audit

**Routers: 16. Endpoints: 46** (plus app-level `GET /` and `GET /health` in `main.py`). **Auth requirement: NONE on every endpoint.**

Full inventory (all under `/api`):

| Method | Path | Purpose | Request → Response | DB effect | FS/ML/RAG effect | Status |
|---|---|---|---|---|---|---|
| **Datasets (6)** — `router.py:27` prefix `/data` |
| POST | `/data/upload` | Upload CSV/Excel | multipart file → id+stats | insert `datasets` | write `uploads/{id}_{filename}`; parse | Live; **no size limit, raw filename in path** |
| GET | `/data/samples` | List samples | → list | — | — | Live |
| POST | `/data/samples/{name}` | Load sample | → id+stats | insert | in-mem load (sklearn/CSV) | Live; id = `md5(name)[:8]` |
| GET | `/data/{id}/eda` | Quick EDA | → EDA dict | — | in-mem read | 500 if id not in memory |
| GET | `/data/{id}/columns` | Columns+target guess | → columns | — | in-mem | Live |
| GET | `/data/{id}/preview` | 30-row preview | → rows | — | in-mem | Live |
| **Validation (2)** — prefix `/validation` |
| POST | `/validation/dataset/{id}` | Validate loaded dataset | → errors/warnings/schema | none | in-mem read | Implemented, no UI |
| POST | `/validation/file` | Validate file path | → same | none | reads arbitrary path (allow-list `startswith` — bypassable) | Implemented, no UI |
| **Quality (1)** |
| POST | `/quality/dataset/{id}` | Health score | → score+issues | none | in-mem | No UI |
| **Cleaning (1)** |
| POST | `/cleaning/dataset/{id}` | Run operations | ops[] → new id+before/after | insert `datasets` + `dataset_versions` | in-mem | No UI |
| **Profiling (1)** |
| POST | `/profiling/dataset/{id}` | Column stats | → overview+columns | none | in-mem | No UI |
| **EDA (1)** |
| POST | `/eda/dataset/{id}` | Full EDA | → distributions/corr/outliers | none | in-mem | No UI (GET `/data/{id}/eda` used instead) |
| **Models (2)** — prefix `/models` |
| POST | `/models/train` | Train one model | dataset_id,target,features,type → metrics+preflight | insert `experiments` | **in-memory model only, never saved to disk** | Live (UI bypassed) |
| POST | `/models/compare` | Train N models | + model_types → results[] | 1 `experiments` per model | in-memory | Live (arena) |
| **AutoML (2)** |
| POST | `/automl/run` | Full AutoML run | dataset_id → ranked results | `experiments` + `model_metadata` | joblib save `storage/models/...` | Live; **no hyperparameter tuning** |
| GET | `/automl/{run_id}` | Fetch run | → run summary | read | — | **BROKEN: run_id never persisted → always 404** (`automl_service.py:29` vs `:78`) |
| **Experiments (3)** |
| GET | `/experiments` | List | → list | read | — | Live |
| GET | `/experiments/{id}` | Detail | → experiment | read | — | Live; no UI consumer |
| DELETE | `/experiments/{id}` | Delete | → ok | delete | — | Live |
| **Explainability (2)** |
| POST | `/explainability/{model_id}/global` | Global SHAP | → importance+artifact | write `shap_global_path` (filter bug → never matches) | write `storage/shap/{id}_global.json` | Works in-session; model must be in RAM |
| POST | `/explainability/{model_id}/local` | Local SHAP | sample idx → contributions | — | write `..._local_{i}.json` | Same |
| **Decision Intelligence (6)** — prefix `/decision-intelligence` |
| GET | `/{model_id}/summary` | Decision summary | → summary | read experiments/model_metadata | may reload joblib | Live; no UI |
| POST | `/{model_id}/predict` | Predict + risk | row → prediction/confidence/risk | read | joblib fallback | Live |
| POST | `/{model_id}/what-if` | What-if | row+deltas → new prediction | read | joblib | Live |
| POST | `/{model_id}/scenarios` | Compare scenarios | rows[] → baseline+diffs | read (never writes `decision_scenarios`) | joblib | Live |
| POST | `/{model_id}/recommendations` | Recommendations | → 5-type rec list | read | SHAP read | Live |
| GET | `/{model_id}/risk` | Risk distribution | → counts/levels | read | joblib | Live |
| **Business Dashboard (10)** — prefix `/business-dashboard` | GET `/overview/{ds}`, `/health/{ds}`, `/models/{ds}`, `/predictions/{ds}/{m}`, `/risk/{ds}/{m}`, `/drivers/{ds}/{m}`, `/recommendations/{ds}/{m}`, `/decision/{ds}`, `/executive/{ds}`, `/status/{ds}` | KPI/health/metrics/predictions/risk/drivers/recs/decision/exec/status | ids → dicts | read | in-mem + joblib | All live; **no UI** |
| **Dashboard (1)** |
| GET | `/dashboard/stats` | Overview counts | → totals/best acc/recent | read | `len(trained_models)` in-mem | Live (UI) |
| **Copilot (4)** — prefix `/copilot` |
| POST | `/copilot/chat` | RAG chat | {message,context,messages} → {response,sources,method} | read experiments (fallback) | Chroma read, Ollama POST | Live; frontend omits `messages` |
| POST | `/copilot/documents` | Ingest PDF | multipart ≤10MB → pages+chunks | **none (no Document row!)** | temp file (deleted), Chroma add | Live; no UI |
| GET | `/copilot/documents` | List docs | → list | none | Chroma read | Live; no UI |
| DELETE | `/copilot/documents/{filename}` | Remove doc | → ok/404 | none | Chroma delete only | Live; no UI |
| **Reports (3)** — prefix `/reports` |
| GET | `/reports/json/{ds}` | JSON report | ?model_id → dict | read | — | Live; no UI |
| GET | `/reports/pdf/{ds}` | PDF report | ?model_id → FileResponse | read | write `storage/reports/datapilot_report_{ds}_{ts}.pdf` | Live; no UI |
| GET | `/reports/latest/{ds}` | Latest PDF | → FileResponse | — | `os.listdir` match by prefix | Live; **prefix match uses unsanitized id** |

**DB effect summary:** writes happen only in upload/sample, cleaning, pipeline, train/compare, AutoML. **Filesystem:** uploads, joblib, SHAP JSON, PDFs, Chroma. **ML:** train/compare/automl/xai/decision. **RAG:** copilot 4 endpoints. **Auth:** none anywhere.

---

## 6. Database Audit

- **Database:** PostgreSQL (Docker `datapilot-pg`, `postgresql+psycopg2://datapilot:datapilot@localhost:5432/datapilot`) with **automatic SQLite fallback** `sqlite:///datapilot_fallback.db` if ping fails (`backend/db/session.py:16-25`).
- **ORM:** SQLAlchemy 2.0 (`DeclarativeBase`). **Migrations:** Alembic; `alembic/env.py:21` injects `settings.DATABASE_URL`; head = **`e5f6a7b8c9d0`**.
- ID strategy: `String(12)` UUID-truncated PKs (`models.py:16-17`).

### Models (7)

| Model / table | Columns (key) | PK | FKs | Relationships | Written by | Read by |
|---|---|---|---|---|---|---|
| `User` / users | id, username (unique), created_at | id | — | datasets, experiments | **NOBODY** (no signup/auth) | **NOBODY** |
| `Dataset` / datasets | id, user_id, name, file_path, file_name, file_size, file_type, row_count, column_count, description, quality_score, status, meta(`metadata` JSON), created/updated | id | user_id→users | versions, experiments | `dataset_repo.create_dataset` ← `dataset_service.py:31`, `cleaning_service.py:124`, pipeline via `register_dataset` | list/get routes, reports |
| `DatasetVersion` / dataset_versions | id, dataset_id, version_number, file_path, row_count, column_count, change_description, pipeline_snapshot JSON, created_at | id | dataset_id→datasets (CASCADE) | dataset | **only** `cleaning_service.py:143-154` | **only** `cleaning_service._get_next_version_number` — no endpoint/report/tests read it |
| `Experiment` / experiments | id, user_id, dataset_id, model_id, dataset_name, model_type, problem_type, metrics JSON, params JSON, feature_columns JSON, target_column, tags JSON, notes, created_at | id | user_id, dataset_id | user, dataset | `experiment_service.log_experiment` ← train/compare/AutoML | experiments routes, dashboard, decision, business |
| `ModelMetadata` / model_metadata | id, experiment_id, dataset_id, model_name, problem_type, target_column, metrics JSON, artifact_path, shap_global_path, created_at | id | experiment_id, dataset_id | — | **AutoML only** (`automl_service.py:48`) | decision_service (disk reload), automl GET (broken filter) |
| `DecisionScenario` / decision_scenarios | id, dataset_id, experiment_id, scenario_name, input_changes JSON, prediction JSON, risk_level, risk_score, created_at | id | dataset_id, experiment_id | — | **NOBODY** (`decision_repo` = 0 callers) | **NOBODY** — table always empty |
| `Document` / documents | id, filename, file_path, content_type, file_size, dataset_id, chunks_count, status, created_at | id | none (dataset_id is plain string) | — | **NOBODY** (copilot ingest never writes it; `document_repo` = 0 callers) | **NOBODY** — table always empty |

### ER diagram

```mermaid
erDiagram
    User ||--o{ Dataset : has
    User ||--o{ Experiment : has
    Dataset ||--o{ DatasetVersion : has
    Dataset ||--o{ Experiment : contains
    Experiment ||--o| ModelMetadata : describes
    Dataset ||--o{ ModelMetadata : describes
    Dataset ||--o{ DecisionScenario : (never populated)
    Experiment ||--o{ DecisionScenario : (never populated)
```

### Where data actually lives

| Data | Location |
|---|---|
| Raw uploaded DataFrames | **Memory only** (`stores.datasets`) + raw file on disk; DB row has metadata only |
| Dataset metadata | DB `datasets` + duplicated in memory |
| Cleaned datasets | New memory entry + DB row (+DatasetVersion); **no cleaned file written to disk** |
| Trained models (train/compare) | **Memory only — never persisted** |
| AutoML models | Disk `storage/models/...joblib` + `ModelMetadata` row |
| Experiment metrics | DB `experiments` |
| SHAP results | Disk `storage/shap/*.json` (+ DB path field, but filter bug means usually unwritten) |
| Reports | Disk `storage/reports/*.pdf` |
| Documents/PDF | **Not stored** (temp file deleted); text+embeddings in Chroma |
| Embeddings | Chroma `storage/vectorstore` |
| Chat history | Frontend memory only (never transmitted) |
| Scenarios, Document rows, Users | Tables exist, **never populated** |

---

## 7. Storage Audit

| Item | Location | Persistence | Format | Lifecycle | Restart behavior |
|---|---|---|---|---|---|
| Uploaded datasets | `uploads/{id}_{filename}` | disk (gitignored) | CSV/XLSX | never deleted (no cleanup job) | file survives; **in-memory df lost → all dataset endpoints 500 until re-upload** |
| Sample datasets | `sample_data/retail_sales.csv` + sklearn loaders | disk | CSV | static | reloadable on demand |
| Cleaned/transformed data | nowhere on disk | memory | — | with session | **lost** |
| Trained model objects | `trained_models` dict | memory | live Python objects | with session | **lost** (train/compare models unrecoverable) |
| AutoML artifacts | `storage/models/{dataset_id}/{experiment_id}.joblib` | disk (gitignored) | joblib | never auto-deleted | survive; reloadable **only via decision-intelligence** (`decision_service._load_model_obj:43-52`); XAI has no disk fallback |
| Model metadata | DB `model_metadata` | DB | row | — | survives (AutoML only) |
| SHAP results | `storage/shap/{model_id}_global.json`, `{model_id}_local_{i}.json` | disk | JSON | never cleaned | survive; copilot XAI context reads global file (`copilot_context.py:75-89`) |
| Reports | `storage/reports/datapilot_report_{sanitized_id}_{YYYYmmdd_HHMMSS}.pdf` | disk | PDF (ReportLab) | latest found by `os.listdir` prefix sort (`report_service.py:256-262`) | survive |
| Documents | **not stored** (temp `NamedTemporaryFile` unlinked, `rag_service.py:32-39`) | — | — | — | only embeddings persist |
| Embeddings/Chroma | `storage/vectorstore`, collection `datapilot_docs` | disk | Chroma PersistentClient | delete via API | survive |
| Ollama models | `D:\Programming\Ollama` (outside project) | disk | GGUF | manual `ollama serve` | must be started manually (not on PATH, no auto-start) |
| Logs | stdout/files `server*.log` (project root, gitignored `*.log`) | disk | text | ad-hoc | n/a |
| Temp files | `%TEMP%` via `tempfile` for PDFs | auto-deleted | — | `finally` unlink | n/a |

**Key fragility (verified):** `stores.py` dicts clear on restart → dataset/model routes then raise "not found in memory" even though DB rows and files exist. `test_pytest.db` / `datapilot_fallback.db` SQLite files exist at project root (untracked; **not covered by `.gitignore`** — currently untracked by luck).

---

## 8. Data Intelligence Audit

| Feature | Implementation | API | Input → Output | Actual logic | Persistence | UI | Status |
|---|---|---|---|---|---|---|---|
| **Upload** | `datasets.py:21-54`, `dataset_service.py:11-53` | `POST /api/data/upload`, `POST /data/samples/{name}` | file → id, stats | save to disk → `pd.read_csv/read_excel` (case-sensitive ext check) → `auto_clean` (drop 100%-null + constant cols, `data_processor.py:18-37`) → `get_quick_stats` quality_score (`:160-197`) | DB row + memory + file | ✅ `data.js` | **Live**; validation engine NOT invoked; no size cap; writes file before format check |
| **Validation** | `core/validation.py` | `POST /validation/dataset/{id}`, `/validation/file` | id/path → `{valid, errors, warnings, schema[]}` | checks: existence, size>500MB→warning only, format whitelist, empty file, unreadable, 0 rows/cols, duplicate col names, per-col dtype/unique/missing/is_numeric (`:16-100`). Whitespace check is dead code (`:71-76` compares already-stripped name). Reads file twice. | **nothing** | ❌ | Implemented, stateless, untested by UI |
| **Quality** | `core/quality.py` | `POST /quality/dataset/{id}` | id → health_score, issues | missing>50/>20/>0 severity; dup rows>10%; constant cols; cardinality>0.9&>50; IQR 1.5 outliers; numeric-like strings>0.8. **Score = 100 − min(missing%×2,30) − min(dup%,20) − 5/constant col − 10 if outliers>5% − 10/type-inconsistency** (`:104-115`) | nothing (read by business service) | ❌ | Implemented + tested (`test_quality.py`) |
| **Cleaning** | `services/cleaning_service.py` | `POST /cleaning/dataset/{id}` | id + operations[] → new id, before/after | 9 ops: fill mean/median/mode, drop_missing, drop_duplicates, drop_columns, remove_outliers(IQR), encode_label, scale_standard, scale_minmax (`:50-102`); unknown op → skipped | **new `datasets` row + `dataset_versions` row** (`:143-154`) + memory | ❌ | Implemented; **only writer of DatasetVersion**; not covered by service tests |
| **Profiling** | `services/profiling_service.py` → `data_processor.py:199-234` | `POST /profiling/dataset/{id}` | id → overview + per-column | mean/std/min/max/median/skew (NaN-safe floats), top-5 values, missing/unique % | nothing | ❌ | Implemented + tested |
| **EDA** | `data_processor.full_eda:247-321`, `eda_service.py` | `POST /eda/dataset/{id}` AND `GET /data/{id}/eda` | id → distributions, correlations, missing, outliers | histograms ≤15 cols/≤500 samples/≤30 bins; Pearson corr matrix; missing counts; IQR outliers ≤10 cols | nothing | ✅ (via GET variant) | Implemented + tested |
| **Preprocessing/Pipeline** | `data_processor.apply_transform:327-390`, `pipeline.py:15` | `POST /pipeline/execute` | dataset_id+steps[] → new id | **10 actions:** drop_missing, fill_missing_mean/median/mode, drop_duplicates, drop_columns, encode_label, scale_standard, scale_minmax, remove_outliers; unknown action silently ignored (`:390`) | new `datasets` row only (**no DatasetVersion** — inconsistent with cleaning) | ✅ `pipeline.js` (8 of 10 exposed) | Live |

**Cross-cutting bug (verified):** routes check DB existence but the DataFrame comes from memory — if the id exists in DB but not `stores.datasets` (e.g., after restart), handlers fall through to `datasets[dataset_id]["df"]` → **KeyError → 500** (`validation.py:20-25`, `quality.py:19-24`, `profiling.py:19-24`, `eda.py:19-24`, `datasets.py:118-149`).

---

## 9. Machine Learning Audit

**File:** `backend/core/ml_engine.py` (train), `evaluation_engine.py` (metrics), `automl_engine.py` (AutoML), `services` + `api/v1/models.py`.

| Area | Actual implementation |
|---|---|
| Problem types | classification + regression; detection: `automl_engine._classify_problem:68-73` (nunique≤20 or string dtype → clf); target guess `_detect_target:50-66` (last numeric/lowest-cardinality); `decision_service:36-40` separately: col named "target" else last col |
| Preprocessing | **Manual, no sklearn Pipeline/ColumnTransformer**: LabelEncoder per categorical (`:83-86`) + target encoder (`:90-101` incl. float-target bin hack); median fill numeric / mode fill object (`:104-106`); **StandardScaler on numeric** (`:109-112`) |
| Split | `train_test_split(test_size=0.2, random_state=42, stratify=None)` (`:120`) — **no stratification** |
| CV | `cross_val_score(cv=min(5,len(X)))` accuracy/r2 (`:188`) — used in metrics, not for model selection |
| Tuning | **None anywhere** (no GridSearch/RandomizedSearch in codebase) |
| Seeds | `random_state=42` hardcoded on all models |

### Algorithms (all in `ml_engine.py` registries)

| Classification | Library | Regression | Library |
|---|---|---|---|
| logistic_regression, decision_tree, random_forest, gradient_boosting, adaboost, svm (SVC probability=True), knn (k=5), naive_bayes (GaussianNB) | sklearn | linear_regression, ridge, lasso, decision_tree, random_forest, gradient_boosting, adaboost, svr, knn | sklearn |
| xgboost (XGBClassifier, `eval_metric=logloss`) — *if installed* | xgboost | xgboost (XGBRegressor) — *if installed* | xgboost |
| lightgbm (LGBMClassifier, `verbose=-1`) — *if installed* | lightgbm | lightgbm (LGBMRegressor) — *if installed* | lightgbm |

**Total: 8+2 classifiers, 9+2 regressors.** Pandas/numpy compat: no deprecated `is_categorical_dtype`/`use_label_encoder` usage found; XGBoost/LightGBM guarded by `try/except` flags `HAS_XGBOOST`/`HAS_LIGHTGBM` (`:26-36`).

**Serialization:** `model_storage.py` — `joblib.dump → storage/models/{dataset_id}/{experiment_id}.joblib` (`:22-28`), `joblib.load` (`:31-34`) — **only AutoML calls save**; `/models/train` and `/compare` never persist the estimator.

**Experiment tracking:** two systems — real: DB `Experiment` rows via `experiment_service` (metrics, params, features, target); dead: `core/experiment_tracker.py` in-memory dict instantiated at `stores.py:20` but **never called**.

---

## 10. AutoML Audit (complete flow)

1. **Problem/target detection** — `detect_problem` (`automl_engine.py:31-48`), user override honored; <10 rows → error (`:116`).
2. **Feature screening** — drop constant + >90% missing columns (`:79-106`).
3. **Candidates** — **ALL keys of CLASSIFIERS/REGRESSORS**, no filtering (`:130`).
4. **Training** — each candidate through `MLEngine.train_model` with default params; per-model errors captured (`:134-146`).
5. **Tuning** — **NONE** (defaults only).
6. **Metric** — accuracy (clf) / r² (reg), user-overridable (`evaluation_engine.py:79-87`).
7. **Ranking** — `rank_models` descending, failed models score −1 (`:96-109`, `:148`).
8. **Best** — `ranked[0]` (`automl_engine.py:158`); service returns `results[0]` (`automl_service.py:26`).
9. **Artifacts** — joblib → `storage/models/{ds}/{exp}.joblib` (`automl_service.py:47`); DB: 1 `Experiment` row (`:33-44`) + 1 `ModelMetadata` row with `artifact_path` (`:48-57`).
10. **To frontend** — POST response strips `model_obj`, returns ranked list + warnings; **`GET /automl/{run_id}` is broken** — `run_id = uuid[:8]` generated at `:29` is never stored, and lookup filters `Experiment.id == run_id` where Experiment ids are separate 12-char UUIDs → **always 404**; also `get_by_experiment(db, run_id)` can never match → `artifact_path` would be `None` even if found.

---

## 11. Model Evaluation Audit

Implemented in `evaluation_engine.py` (+ `ml_engine.py:150-269`):

| Classification | Regression |
|---|---|
| accuracy ✅ | MAE ✅ |
| precision ✅ (weighted if >2 classes else binary, `:240`) | MSE ✅ |
| recall ✅ | RMSE ✅ |
| F1 ✅ | R² ✅ |
| AUC-ROC ✅ (scalar `roc_auc_score`, `:35-39`) | — |
| confusion matrix ✅ (`:47-49`) | — |
| classification_report ✅ (`:52-63`) | — |
| cv_mean / cv_std ✅ (`ml_engine.py:189-190`) | cv_mean/cv_std (r2) |

**Not present:** ROC curve points/plot, PR curve, log-loss, MAPE, median-AE. Evaluation happens inside `MLEngine.train_model` (hold-out test set) and `EvaluationEngine.evaluate*` (reused by AutoML); exposed via train/compare/automl responses and `Experiment.metrics` JSON.

---

## 12. Explainable AI (XAI) Audit

**File:** `backend/core/xai_engine.py` + `services/xai_service.py` + `api/v1/explainability.py`.

- **Library:** SHAP (`shap>=0.42.0`).
- **Explainers:** `TreeExplainer` → tree models (DT/RF/GBM/Ada) `:58-59`; `LinearExplainer` → LR/Ridge/Lasso `:60-61`; `KernelExplainer` (background sample ≤100) → SVC/SVR `:62-63`, KNN `:64-65`, GaussianNB `:66-67`.
- **Gap:** XGBoost/LightGBM are in **no supported set** (`:28-46`) → `{"status":"unsupported"}`.
- **Global:** input = model + numeric X (non-numeric dropped → categorical contribution lost; `fillna(0)`) → output `feature_importance` = mean|SHAP| per feature, saved to `storage/shap/{model_id}_global.json` (`:94-104`).
- **Local:** `sample_index` → `predicted_value`, `predicted_proba`, `contributions[{feature, value, shap_value, direction}]`, saved `{model_id}_local_{i}.json` (`:150-161`).
- **Fallbacks:** SHAP missing → `unavailable`; unsupported type → `unsupported`; exception → `error` — all mapped to HTTP 400 (`explainability.py:23-24,43-44`); model not in RAM → 404 (`xai_service.py:16-17`, **no disk reload path**).
- **Storage → DB:** `update_shap_path` called with model_id against an `experiment_id==` filter (`model_metadata_repo.py:31`) → **never matches → `shap_global_path` not persisted**; additionally `xai_service.py:20,41` reads `datasets[...].get("target_column")` which `dataset_service` never sets → target column leaks into SHAP input as a feature bug.
- **Frontend:** none. **Copilot consumption:** global SHAP JSON feeds XAI context (`copilot_context.py:75-89`).
- **API:** `POST /api/explainability/{model_id}/global|local`. Tests: `tests/test_xai.py` (8).

---

## 13. Decision Intelligence Audit

| Component | Implementation | API | Logic | Persistence | Frontend |
|---|---|---|---|---|---|
| Prediction | `decision_service.py:74-109` | `POST /decision-intelligence/{model_id}/predict` | row → predict + proba → confidence; classification or regression insight | none | ❌ |
| Risk calculation | `decision_engine.py:90-114` | same + `/risk` | **score = 0.5×(1−p)×100 + 0.3×uncertainty×100 + 0.2×(outlier?100:0)**, clamp 0-100; regression uses pseudo-prob `|p|/(|p|+1)` (`decision_service.py:116-155`) | none | ❌ |
| Risk levels | `_risk_level:116-124` | — | ≤25 LOW, ≤50 MEDIUM, ≤75 HIGH, else CRITICAL. (`RISK_THRESHOLDS` const at `:14` is dead — never referenced) | none | ❌ |
| Recommendations | `recommendation_engine.py` | `POST .../recommendations` | 5 types: RISK (from level), FEATURE (top-3 importance + SHAP direction `:78-131`), CONFIDENCE (conf<0.5), OUTLIER, MODEL (AutoML best `:177-203`); priorities HIGH/MEDIUM/LOW, dedup, sort | none (recs recomputed per call) | ❌ |
| What-if | `decision_engine.what_if:143-176`, `decision_service:162-180` | `POST .../what-if` | validates feature names, perturbs row, re-predicts, `_interpret_change` delta narrative; category cols coerced to 0 without encoder (`:179-205`) | none | ❌ |
| Scenario comparison | `compare_scenarios:232-264` | `POST .../scenarios` | baseline + per-scenario diff | **does NOT write `decision_scenarios` table** (repo dead) | ❌ |
| Decision summary | `decision_service:266-324` | `GET .../summary` | combines prediction, risk, recs, notes | none | ❌ |
| Context consumed | ML predictions (live model), XAI (SHAP JSON + `feature_importances_`), dataset context (in-memory df), business rules (hardcoded thresholds in engine) | | | | |

**Dead code:** `decision_service._get_target_column(db, ...)` is called **without** `db` at 6 sites → DB fallback branch dead; `DecisionScenario` table never populated.

---

## 14. AI Copilot Audit

- **Frontend:** `frontend/js/pages/copilot.js` — chat bubbles, 6 suggestion chips, `POST /api/copilot/chat`. **Conversation history array exists but is never sent** (`copilot.js:132` sends `{message, context}` only) → backend `messages[]` always empty. No document upload UI, no streaming.
- **API:** 4 endpoints (§5). `messages[]` accepted (`copilot.py:27`), Ollama env read via `os.getenv` (`copilot.py:37-38`).
- **Routing:** `query_router.py:10-66` multi-label keyword classifier → categories DOCUMENT / DATASET / EDA / MODEL / XAI / DECISION / GENERAL (keep categories ≥50% of max score).
- **Context sources fused** (`copilot_context.py` + `rag_service.py:70-81`): Chroma doc chunks; dataset stats/missing (`:11-32`); EDA describe + correlations>0.7 (`:35-60`); trained models in RAM (`:63-72`); XAI `storage/shap/{model_id}_global.json` (`:75-89`); decision/model features (`:92-102`); last 6 history messages (`generator.py:109-116`); format instruction (`:119-127`). If doc + datapilot contexts both empty → forced DataPilot fallback.
- **Conversation memory:** backend stateless; frontend-only `chatHistory` (no persistence, no limit). `COPILOT_HISTORY_LIMIT` config unused.
- **Failure modes:** Ollama down → literal `[Ollama unavailable: <err>]` in the answer (`generator.py:191-192`); Ollama empty → "I don't have enough information…" (`:183-184`); Chroma empty → **no "upload documents first" notice** (unlike original CLEANchatbot) → falls through to generic context (`rag_service.py:80-81`); `rag_service.chat` exception → rule-based Groq/fallback via `ai_copilot.py:86-94` (`method:"rule_based"`); that also failing → canned internal-error string (`:95-98`).

---

## 15. CLEANchatbot / RAG Audit

### Pipeline trace (all verified file:line)

```
POST /api/copilot/documents (.pdf ext only, ≤10 MB hardcoded — settings.MAX_DOCUMENT_SIZE_MB unused)
  → rag_service.ingest: tempfile (deleted in finally — PDF itself is NEVER persisted)
  → processor.extract_text_from_pdf: pymupdf.open → page.get_text() per page, empty skipped (processor.py:17-29)  [PyMuPDF ✅]
  → chunk_text: CHUNK_SIZE=1000, OVERLAP=200 chars, recursive separators ["\n\n","\n",". "," ",""], per-page, overlap = prepend prev tail 200 (processor.py:13-14,36-95)
  → embedder: sentence-transformers all-MiniLM-L6-v2 (384-dim) singleton (embedder.py:10-17)  [Sentence Transformers ✅]
  → Chroma PersistentClient {STORAGE_DIR}/vectorstore, collection "datapilot_docs", ids "{src}_p{page}_c{chunk}", dup-skip (rag_service.py:14-22)  [Chroma ✅]
POST /api/copilot/chat
  → retriever: collection.query top_k=5, Chroma L2 distance as score (retriever.py:16-30, rag_service.py:45-48)
  → query_router (categories) + copilot_context.build_full_context → generator.build_context_sections
  → prompt (generator.py:22-46): "You are DataPilot AI Copilot… Answer ONLY using the provided context below.
     If the context does not contain enough information, say 'I don't have enough information to answer that.'
     Do NOT make up facts… / Format instruction / Conversation History / Context sections / User Question / Answer:"
  → Ollama POST OLLAMA_BASE_URL (default http://localhost:11434/api/generate), model OLLAMA_MODEL (gemma3:4b-it-q4_K_M),
     httpx timeout 60.0s, stream=False (generator.py:174-179)
  → grounding: extractive shortcut for doc-only queries (top-4 keyword-scored lines, no LLM, generator.py:149-151);
     otherwise per-sentence support ≥ ceil(2/3) keywords else sentence dropped (:91-106,186-188)
  → attribution: "[Source: {file}, Page {n}]" prefix (:137) + sources[] (:164-171)
  → response {answer, sources, method: extractive|ollama_grounded|ollama|ollama_empty|error, categories}
```

### CLEANchatbot provenance

| DataPilot file | CLEANchatbot origin | Verdict |
|---|---|---|
| `backend/core/rag/processor.py` | `backend/app/ingest/processor.py` | Modified: `fitz`→`pymupdf`, 1000/200 inlined, dedupe bug fixed, returns counts |
| `backend/core/rag/embedder.py` | `backend/app/rag/embedder.py` | Near-verbatim (model name inlined) |
| `backend/core/rag/retriever.py` | `backend/app/rag/retriever.py` | Modified: params instead of config; +`list_documents`/`delete_document` |
| `backend/core/rag/generator.py` | `backend/app/rag/generator.py` + `config.SYSTEM_PROMPT` | Heavily modified: dict return with `method`, DataPilot context sections, sources attribution, DataPilot-branded prompt |
| `backend/api/v1/copilot.py` | `backend/app/api/routes.py` | Modified: JSON API `/chat`,`/documents` vs PlainText `/ask`,`/ingest`; +10MB limit, list/delete, RAG→rules fallback |
| `backend/services/rag_service.py` | flow of `routes.py` | **New orchestration** (router + context fusion); temp-file idiom copied |
| `backend/core/ai_copilot.py`, `copilot_context.py`, `query_router.py` | none | DataPilot-original |

---

## 16. Copilot Context Fusion

**Mode: query-routed with automatic fallback (mixed).** Flow: `copilot.py:22` → `query_router.classify(question)` → `rag_service.chat:70-81` (fetch Chroma docs if DOCUMENT; build DataPilot context if other categories; if both empty → force DataPilot) → `copilot_context.build_full_context:105-127` (dataset + EDA + models + XAI + decision snippets) → `generator.build_context_sections:130-143` (context sections + history last-6 + format instruction) → grounded Ollama call. Document RAG, dataset, EDA, ML, XAI, and Decision contexts are therefore combined **automatically per query class**, not manually selected by the user.

---

## 17. Business Dashboard Audit

- **APIs:** 10 GET endpoints under `/api/business-dashboard` (§5). **No frontend page** (unlike original DataForge dashboard — this is API-only).
- **Data sources:** in-memory `stores.datasets`/`trained_models` + DB `experiments` + joblib reload + SHAP files.
- **KPIs** (`business_decision_service.py:142-167`): rows, cols, quality_score, total_experiments, models_trained, best_metric (accuracy > r2 > f1 `:91`).
- **Decision status thresholds** (`:85-105`): quality<40 → INSUFFICIENT_DATA; metric<0.5 & quality<60 → INSUFFICIENT_DATA; high_risk_pct>0.3 or metric<0.6 → CRITICAL; >0.15 or <0.75 → ATTENTION_REQUIRED; >0.05 or <0.85 → CAUTION; else POSITIVE.
- **Risk:** sample ≤50 predictions → level counts + high_risk_pct (`:243-270`); regression risk always `risk_score(0.5)` → fixed 25/LOW (`:267,313` — bug).
- **Drivers:** top-10 `feature_importances_` (`:273-290`). **Recommendations:** via `RecommendationEngine` (`:293-318`).
- **Charts:** none server-side; frontend has no page. **Executive summary:** narrative builder (`:371-426`).
- **vs DataForge:** original dashboard was DataForge's static stats view; this adds decision status, rationale, risk, drivers, executive summary — but all endpoints are unconsumed by the current UI.

---

## 18. Reporting Audit

- **JSON** (`report_service.generate_json_report:28-46`): sections = executive_summary, overview, data_health, model_performance, prediction_insights, risk_summary, top_drivers, recommendations, decision.
- **PDF** (`:53-253`): ReportLab `SimpleDocTemplate` A4, custom styles; **8 sections**: Exec Summary, Dataset Overview table, Data Quality, Model Performance (top-5), Risk Analysis, Top Drivers (top-8), Recommendations (top-8), Business Decision + evidence. **No Copilot section.**
- **Storage:** `storage/reports/datapilot_report_{sanitized_id}_{YYYYmmdd_HHMMSS}.pdf` (`:18-21`).
- **API:** `GET /api/reports/json|pdf|latest/{dataset_id}` (§5). **Download mechanism:** `FileResponse`. `get_report_path` lists dir sorted desc, `startswith("datapilot_report_" + dataset_id)` — matches unsanitized id against sanitized filenames (mismatch risk) and **ignores `model_id`**; prefix matching could cross-match datasets sharing an id prefix (`report_service.py:256-262`).
- **Frontend:** none.

---

## 19. Testing Audit

- **Framework:** pytest (`pytest>=7.0.0` in requirements). Test files: 12 unit/API files in `tests/` + `conftest.py` + root `test_integration.py`.
- **Safe commands run during this audit:**
  - `pytest --collect-only -q` → collection succeeds.
  - **`pytest -q` → `182 passed, 1 skipped, 1 error in 140.03s`** (the 1 skip: `tests/test_validation.py:90` `skipif`; the 1 error: `test_integration.py::test` — it requires a **running server on :8000**, which was intentionally not started).
- **Breakdown by file** (def test_ counts): automl 11, block5_business 44, cleaning 10, copilot 33, decision 22, evaluation 9, imports 20, model_storage 4, profiling_eda 11, quality 10, validation 10, xai 8 = 192 defs (parametrization/fixtures account for collection differences; authoritative count is pytest's **183 collected in tests/**).
- **Coverage by area:** unit+API for validation/quality/cleaning/profiling/EDA/automl/evaluation/XAI/decision/business/copilot(33 tests incl. RAG w/ mocks)/imports/model_storage. **Integration:** `test_integration.py` — 34 endpoint checks using `requests` against a live server (historically 34/34 passing; **NOT re-verified this run** — no persistent server allowed).
- **No coverage measurement exists** (no pytest-cov). No security test suite, no RAG tests hitting real Ollama (mocked), no frontend tests.

---

## 20. Security Audit

| Sev | Finding | Evidence |
|---|---|---|
| **CRITICAL** | **Zero authentication/authorization** on all 46 endpoints; only middleware is CORS | `main.py:46`, `router.py:27-42` |
| **CRITICAL** | `user_id` in schema but never written/read → no tenant isolation, IDOR by design | `db/models.py:39,88`; no route usage |
| **CRITICAL** | Dataset upload **path traversal**: raw `file.filename` embedded in path (`{dataset_id}_{file.filename}`) before extension check; `../` escapes `uploads/` | `datasets.py:29-31` |
| **CRITICAL** | Dataset upload **no size limit**; whole body read into memory (`await file.read()`) → trivial DoS | `datasets.py:25,30` |
| **CRITICAL** | Stored XSS: attacker-controlled CSV/dataset names interpolated raw into `innerHTML` | `arena.js:97-98,151-156`, `experiments.js:104-110`, `dashboard.js:147-148`, `data.js:67-76` (38 unescaped sinks; escape helper `utils.js:23-45` used in only 2 places) |
| HIGH | `detail=str(e)` in **36 places** in `api/v1` → internal error disclosure; also rendered unescaped client-side (`e.message` toasts) | grep count = 36; `pipeline.js:178`, `copilot.js:150`, … |
| HIGH | Path-probe read: request `context.model_id` joined into `storage/shap/{model_id}_global.json` then `open()` | `copilot_context.py:78-81` |
| HIGH | `/validation/file` containment `realpath.startswith(allowed_dir)` → sibling-prefix bypass (`uploads_evil`), accepts client absolute paths | `validation.py:36-41` |
| HIGH | No rate limiting, no request-size middleware (only CORS) | grep slowapi/Limiter → 0; `main.py:46` |
| HIGH | `HOST=0.0.0.0` default → server on all interfaces | `config.py:19`, `main.py:78-83` |
| HIGH | CORS `allow_credentials=True` + `methods/headers=["*"]`, origins raw `.split(",")`; docs invite `CORS_ORIGINS=*` | `main.py:46-52`, `.env.example:13` |
| HIGH | Prompt injection: question, history, and retrieved PDF chunks interpolated verbatim into prompt; document content trusted as instruction | `generator.py:157-162,109-116,130-143` |
| MEDIUM | `joblib.load` deserializes artifact from DB path with no integrity check → pickle RCE if storage/DB tampered | `model_storage.py:34`, `decision_service.py:50` |
| MEDIUM | Report lookup by unsanitized `startswith` prefix → potential cross-dataset PDF disclosure | `report_service.py:258-261` vs `:18-21` |
| MEDIUM | Truncated/predictable IDs: `uuid4()[:8]/[:12]`; sample dataset ids = deterministic `md5(name)[:8]` (~32-bit space) | `db/models.py:17`, `datasets.py:70`, `models.py:43` |
| MEDIUM | No `logger.exception`/traceback logging anywhere → errors either leak as HTTP detail or vanish | grep → 0 |
| MEDIUM | `.gitignore` gaps: `*.db`, `.pytest_cache/`, `.playwright-mcp/` not ignored (currently untracked, but committable) | `.gitignore:1-37` |
| MEDIUM | Raw LLM/network exception text returned in chat answer body | `generator.py:192` |
| LOW | Upload writes file **before** format validation (unsupported files land on disk) | `datasets.py:30-39` |
| LOW | Case-sensitive extension check (`.CSV` rejected) | `datasets.py:34-39` |
| LOW | Copilot PDF: ext + 10MB enforced, no MIME/magic-byte check → corrupt PDF = 500 | `copilot.py:105-111,123-126` |
| INFO | **No SQL injection** (only raw `text()` = literal `SELECT 1`); **no command injection** (0 subprocess/os.system/eval/exec) | `session.py:19`; grep → 0 |
| INFO | Timeouts: Ollama 60s, Groq 30s; no other outbound calls | `generator.py:174`, `ai_copilot.py:131` |
| INFO | `GROQ_API_KEY` env-only, Bearer header, never logged/returned; `.env` gitignored (verified `git check-ignore`) | `ai_copilot.py:9,118`; `.gitignore:12` |
| INFO | `DELETE /copilot/documents/{filename}` touches Chroma only (no filesystem) → no traversal | `copilot.py:136-142` |

---

## 21. Dependency Audit

`requirements.txt` (22 pins, all minimum-version style):

| Group | Packages |
|---|---|
| Web | fastapi, uvicorn[standard], python-multipart, python-dotenv, pydantic-settings, httpx |
| Data | pandas, numpy, scipy |
| ML | scikit-learn, xgboost, lightgbm, shap, joblib |
| DB | sqlalchemy, alembic, psycopg2-binary |
| RAG | chromadb, sentence-transformers, pymupdf |
| Reports | reportlab |
| Testing | pytest |

- **Used but not declared:** `requests` (`test_integration.py:2`); `openpyxl`/`xlrd` needed at runtime for `.xlsx/.xls` upload (`datasets.py:36-37` reads via pandas) — **not declared** (works only if present in environment — NOT VERIFIED whether installed).
- **Declared but unused/optional:** GROQ handled via httpx (no package needed) ✓; all others have import sites. No suspicious conflicts observed; versions are floor-pins (≥), so builds are not reproducible.
- **Missing:** no pytest-cov, no lint tooling, no dev/prod dependency separation.

---

## 22. Configuration Audit (names only, no secret values)

| Setting | Default (config.py) | Actually used? |
|---|---|---|
| APP_NAME / APP_VERSION | DataPilot AI / 3.0.0 | ✅ FastAPI title |
| DEBUG | false (`true` in .env) | ✅ only uvicorn `reload` (`main.py:82`) |
| HOST / PORT | 0.0.0.0 / 8000 | ✅ `main.py:80-81` |
| CORS_ORIGINS | localhost:8000,… | ✅ `main.py:48` |
| DATABASE_URL | PG datapilot@localhost:5432 | ✅ `session.py:17`, `alembic/env.py:21` (`.env` also contains DB password — not printed) |
| GROQ_API_KEY | "" | ✅ read via `os.environ` in `ai_copilot.py:9` (config field itself unused) |
| OLLAMA_BASE_URL / OLLAMA_MODEL | gemma3:4b… | ✅ via `os.getenv` in `copilot.py:37-38`; **config fields unused**; rag_service has its own hardcoded fallback (`:67-68`) |
| CHROMA_PERSIST_DIR | "" | ❌ **0 uses** — Chroma path hardcoded to `{STORAGE_DIR}/vectorstore` |
| RAG_TOP_K | 5 | ❌ **0 uses** — top_k hardcoded 5 in `rag_service.py:45` |
| COPILOT_HISTORY_LIMIT | 10 | ❌ **0 uses** — generator hardcodes last 6 |
| DOCUMENT_STORAGE_DIR | "" | ❌ **0 uses** (documents never persisted) |
| MAX_DOCUMENT_SIZE_MB | 10 | ❌ **0 uses** — 10 MB hardcoded in `copilot.py:109` |
| FRONTEND_DIR/UPLOAD_DIR/SAMPLE_DATA_DIR/STORAGE_DIR | Path(...) | ✅ (mkdir at import, `config.py:56-58`) |

**5 dead settings** (CHROMA_PERSIST_DIR, RAG_TOP_K, COPILOT_HISTORY_LIMIT, DOCUMENT_STORAGE_DIR, MAX_DOCUMENT_SIZE_MB) — their `.env.example` values mislead operators. Deprecated pydantic class-`Config` (warning shown in pytest output).

---

## 23. DFD Mapping

| DFD node | Status | Evidence |
|---|---|---|
| 1.0 UI | **PARTIAL** | 6-page vanilla SPA works, but only 11/46 endpoints consumed; no UI for 9 DFD nodes below |
| 2.0 FastAPI Backend | **IMPLEMENTED** | `backend/main.py`, 16 routers, 46 endpoints |
| D1 PostgreSQL | **IMPLEMENTED** (with SQLite fallback) | `db/session.py`, 7 tables, 5 Alembic migrations; some tables never written |
| D2 File Storage | **IMPLEMENTED** | `uploads/`, `storage/{models,shap,reports}` |
| D3 Redis | **NOT IMPLEMENTED** | 0 references in code/requirements |
| 3.0 Data Validation | **IMPLEMENTED (backend only)** | `core/validation.py`, 2 endpoints; not wired to upload, no UI |
| 4.0 Quality Assessment | **IMPLEMENTED (backend only)** | `core/quality.py` scoring, 1 endpoint; consumed internally by business service |
| 5.0 Data Cleaning | **IMPLEMENTED (backend only)** | `cleaning_service.py`, 9 ops, writes DatasetVersion; no UI |
| 6.0 Data Profiling | **IMPLEMENTED (backend only)** | `profiling_service.py` + `data_processor.py:199-234`; no UI |
| 7.0 EDA | **IMPLEMENTED** | `full_eda:247` + `GET /data/{id}/eda`; UI shows EDA cards |
| 8.0 AutoML | **PARTIAL** | `automl_engine.py` works end-to-end but **no tuning**, `GET /{run_id}` always 404, no UI |
| 9.0 Model Evaluation | **IMPLEMENTED** | `evaluation_engine.py` — 5 clf + 4 reg metrics, confusion matrix; no ROC plots |
| 10.0 Explainable AI | **PARTIAL** | SHAP global/local work in-session; XGB/LGBM unsupported; no disk reload; `shap_global_path` never saved; no UI |
| 11.0 Decision Intelligence | **IMPLEMENTED (backend only)** | 6 endpoints, risk/what-if/recs/summary; scenarios not persisted; no UI |
| 12.0 AI Copilot | **PARTIAL** | RAG chat works; history never sent from UI; no doc-upload UI; no "no docs" notice |
| 13.0 Report Generator | **IMPLEMENTED (backend only)** | JSON + PDF ReportLab, 3 endpoints; **no download UI** |
| 14.0 Business Decision Dashboard | **PARTIAL** | 10 endpoints implemented; **zero frontend** |
| 15.0 Business Decisions | **IMPLEMENTED** (as API output) | decision status/rationale/executive summary via 11.0+14.0 outputs; nothing persisted as a "decision" record |

---

## 24. Feature Matrix

| Feature | Backend | API | DB | Storage | Frontend | Tests | Status |
|---|---|---|---|---|---|---|---|
| Upload/samples | ✅ | 3 | ✅ Dataset row | ✅ uploads/ | ✅ | ✅ | **Working** |
| Validation | ✅ | 2 | — | — | ❌ | ✅ | Backend-only |
| Quality | ✅ | 1 | — | — | ❌ | ✅ | Backend-only |
| Cleaning | ✅ | 1 | ✅ Dataset+Version | — | ❌ | ⚠️ partial | Backend-only |
| Profiling | ✅ | 1 | — | — | ❌ | ✅ | Backend-only |
| EDA | ✅ | 2 | — | — | ✅ (1 of 2) | ✅ | Working |
| Pipeline | ✅ | 1 | ✅ Dataset | — | ✅ (8/10 steps) | ⚠️ | Working |
| Train/Compare | ✅ | 2 | ✅ Experiment | ❌ model not saved | ✅ (compare only) | ✅ | Working (restart-fragile) |
| AutoML | ✅ | 2 (1 broken) | ✅ Exp+Meta | ✅ joblib | ❌ | ✅ | Partial |
| Evaluation | ✅ | via train | ✅ metrics JSON | — | ⚠️ confusion in arena | ✅ | Working |
| XAI/SHAP | ✅ | 2 | ⚠️ path never saved | ✅ shap/*.json | ❌ | ✅ | Partial |
| Decision Intelligence | ✅ | 6 | ⚠️ scenarios never written | ⚠️ joblib reload | ❌ | ✅ | Backend-only |
| Copilot chat | ✅ | 1 | — | Chroma read | ⚠️ history not sent | ✅ (33) | Working |
| Document RAG | ✅ | 3 | ❌ Document table empty | ✅ vectorstore | ❌ | ⚠️ | Backend-only |
| Business Dashboard | ✅ | 10 | — | ⚠️ | ❌ | ✅ (44) | Backend-only |
| Reports | ✅ | 3 | — | ✅ PDFs | ❌ | ✅ | Backend-only |
| Experiments mgmt | ✅ | 3 | ✅ | — | ⚠️ list/delete only | ✅ | Working |
| Auth | ❌ | ❌ | ❌ (users empty) | — | ❌ | ❌ | **Missing** |
| Redis/Docker/CI | ❌ | ❌ | — | — | — | ❌ | **Missing** |

---

## 25. Current Completion Estimate (by subsystem)

| Subsystem | Status | Evidence | Missing pieces |
|---|---|---|---|
| Data Intelligence | ~85% backend, ~35% end-to-end | 7 features implemented + tested; upload/pipeline/EDA have UI | validation not wired to upload; no UI for 4 features; restart KeyError bug |
| ML | ~80% | 19 algorithms, CV, metrics, tests | no tuning, no stratify, manual preprocessing (no Pipeline), models not persisted from /train,/compare |
| AutoML | ~60% | full run + ranking + artifact save | no hyperparameter search; GET run always 404; no UI |
| XAI | ~60% | SHAP global/local + artifacts | XGB/LGBM unsupported; no disk reload; shap path never persisted; non-numeric dropped; no UI |
| Decision Intelligence | ~75% | 6 endpoints, risk/recs/what-if all implemented + tested | scenarios not persisted; dead target-column fallback; no UI |
| RAG/Copilot | ~70% | full CLEANchatbot pipeline integrated, context fusion, grounding | history never transmitted; no doc UI; no Document DB rows; no "empty index" notice; prompt-injection surface |
| Business Intelligence | ~70% | 10 endpoints + KPIs/status/exec summary | regression risk constant bug; 100% no frontend |
| Reports | ~80% | JSON+PDF, 8 sections, latest mechanism | no UI; prefix-match bug; model_id ignored; no Copilot section |
| Frontend | ~45% | 6 wired pages, clean hash router | 35 endpoints unreachable (validation/quality/cleaning/XAI/decision/business/reports/AutoML/docs); XSS sinks; no charts lib |
| Database | ~70% | 7 tables, Alembic chain complete, PG+SQLite fallback | 3 tables never written (users, documents, decision_scenarios); DataFrame state not persisted; no user story |
| Security | ~30% | no injection classes (SQL/cmd), .env ignored, timeouts set | **no auth at all**, upload traversal, unlimited upload, XSS, no rate limits, error leakage (36×) |
| Testing | ~75% (backend) | 182 passed + 1 skipped; 34-endpoint integration suite exists | integration not runnable w/o server; no coverage tooling, no security/frontend tests |
| Infrastructure | ~25% | works locally, PG in Docker (manual) | no Dockerfile/compose in repo, no CI, no Redis, Ollama manual start, 5 dead settings |

*Percentages = (implemented items verified by code+tests) ÷ (items required for that subsystem's DFD definition), counted per item above — not lines-of-code.*

---

## 26. Technical Debt (code-supported only)

1. **In-memory state as primary store** — `stores.py:14-15` DataFrames & models; every route 500s after restart despite DB rows/files existing (KeyError fallthrough, §8).
2. **Two divergent ID widths** — 8-char (register via uuid[:8]) vs 12-char DB PKs; pipeline uses `uuid4()[:8]` (`pipeline.py:31`) while models are String(12).
3. **Dead modules:** `core/experiment_tracker.py` (+ its singleton), `services/evaluation_service.py`, `db/repositories/decision_repo.py`, `document_repo.py`, `db/document_model.py` (table never written), empty packages `backend/{ml,models,rag,schemas,scripts,storage,workers}`, `RISK_THRESHOLDS` const, `dataset_repo.count/update/create_version`, `model_metadata_repo.get_by_id`, unused `EvaluationEngine` import (`business_decision_service.py:11`), unused `self.evaluation` (`automl_engine.py:25`), unused `file_name` param (`validation.py:16`), dead whitespace check (`validation.py:71-76`).
4. **Broken AutoML GET** — run_id never persisted (`automl_service.py:29` vs `:78`); artifact lookup filter mismatch (`:81`).
5. **XAI persistence bugs** — `update_shap_path` filter mismatch (`model_metadata_repo.py:31`), `target_column` never set on dataset dict (`xai_service.py:20,41`).
6. **Inconsistent persistence policy** — cleaning writes DatasetVersion, pipeline doesn't; AutoML saves joblib, /train doesn't; PDFs saved, source documents not.
7. **5 dead config settings** + duplicated Ollama defaults in 3 places (`config.py:30-31`, `rag_service.py:67-68`, `copilot.py:37-38`).
8. **Duplicated frontend helper** (`toggleMobileSidebar` in `app.js:46` and `utils.js:90`); hardcoded catalogs in `arena.js:107` and `pipeline.js:33`.
9. **36× `detail=str(e)`** error leakage; zero `logger.exception`.
10. **Deprecated pydantic class-Config** (`config.py:47-50`) — pytest warning; will break at Pydantic V3.
11. **Decision split-brain** — risk level thresholds hardcoded in `_risk_level` while a dead const says something else; regression risk always 25/LOW.
12. **Dual dashboard stats** — `dashboard/stats` counts `len(trained_models)` (memory) while `total_datasets` counts DB → inconsistent numbers.

---

## 27. What Is Actually Working

### Confirmed Working (tests + code + prior runtime evidence)
- Upload/sample load → in-memory EDA/preview/columns/pipeline (UI + API + tests)
- Validation/quality/profiling engines (unit-tested; API tested)
- Cleaning engine with 9 operations + DatasetVersion write
- Train + compare (9-19 algorithms), evaluation metrics, confusion matrix, classification report, CV
- AutoML run: detect → train-all → rank → joblib + DB metadata (POST works; `tests/test_automl.py` 11)
- SHAP global/local for sklearn linear/tree/SVM/KNN/NB models (`tests/test_xai.py`)
- Decision intelligence: predict, risk score/levels, what-if, scenario compare, recommendations, summary (`tests/test_decision.py` 22)
- Business dashboard 10 endpoints + JSON/PDF reports (`tests/test_block5_business.py` 44)
- Copilot: RAG ingest+chat with grounding/sources, fallbacks (`tests/test_copilot.py` 33; runtime-verified earlier: `200 OK in 2.5s`)
- 5-migration Alembic chain, PG-with-SQLite-fallback session
- **Unit suite: 182 passed, 1 skipped (this audit)**

### Partially Working
- AutoML `GET /{run_id}` (always 404), XAI persistence paths, copilot conversation history, pipeline step coverage, experiments detail UI, dashboard counts after restart.

### Not Implemented
- Authentication/authorization, Redis, Docker assets, CI, hyperparameter tuning, ROC/PR curves, frontend for 35 endpoints, document upload UI, report download UI, Document/DecisionScenario/User persistence, rate limiting, coverage tooling.

### Cannot Verify (constraints honored)
- `test_integration.py` 34-endpoint live run (requires persistent server — **1 collection error without it**); production deployment behavior; PG-specific migration run against live Docker DB (Alembic head state `e5f6a7b8c9d0` known from history, not re-run).

---

## 28. Current End-to-End User Journey (only stages that actually work)

```
Open http://localhost:8000
→ Dashboard stats (#dashboard)
→ Upload CSV or load sample (#data)
→ Auto-EDA + preview (#data)
→ Build 8-step preprocessing chain → Execute → new dataset (#pipeline)
→ Select target → compare up to 10 models → leaderboard + confusion matrix (#arena)
→ Browse/delete experiments (#experiments)
→ Chat with Copilot about dataset/EDA/model/risk (#copilot)   [no multi-turn history, no PDF upload from UI]

(Backend-only, reachable via API/docs — no UI:)
→ Validate / Quality / Clean / Profile
→ POST /automl/run (ranked models + saved artifacts)
→ SHAP global/local explainability
→ Predict → risk score → what-if → recommendations → decision summary
→ 10 business-dashboard endpoints → executive summary
→ Upload PDF (API) → grounded RAG answers with [Source: file, page]
→ GET /reports/json|pdf → downloadable PDF report
```

---

## 29. What Should Be Built Next

### Immediate Priorities (stability/security blockers)
1. **Authentication + per-user scoping** — *Why:* every endpoint is anonymous and `user_id` is dead. *Impact:* makes multi-user/deployment possible, closes CRITICAL findings. *Difficulty:* medium. *Depends on:* User model wiring, frontend login.
2. **Fix restart-fragility (persist DataFrames or reload from `file_path`)** — *Why:* 8 route groups 500 after restart; DB rows exist but memory doesn't. *Impact:* reliability + enables real deployments. *Difficulty:* low-medium (loader in `stores`/service layer). *Depends on:* cleaning/pipeline writing files (currently they don't).
3. **Upload hardening** — sanitize `file.filename` (basename), size cap, case-insensitive ext, validate before write. *Why:* CRITICAL traversal + DoS. *Difficulty:* low.
4. **Fix AutoML `GET /{run_id}`** — persist run_id on Experiment (tags/notes or column) or return Experiment id. *Why:* documented API always 404. *Difficulty:* low.
5. **Persist models from `/models/train` & `/compare`** (call `model_storage.save_model` + ModelMetadata) — *Why:* XAI/decision break after restart for the primary training path. *Difficulty:* low.

### Important Improvements (quality)
6. XSS pass: escape all `innerHTML` sinks (helper already exists in `utils.js`); send `chatHistory` as `messages` from `copilot.js`.
7. Replace `detail=str(e)` with generic messages + `logger.exception` server-side (36 sites).
8. Remove dead code listed in §26 (experiment_tracker, evaluation_service, decision/document repos, empty packages, 5 dead settings).
9. Frontend coverage for backend-only features — priority order: **Reports (download), Cleaning/Quality/Validation wizard, Explainability, AutoML, Business Dashboard** (they exist and are tested; only UI missing).
10. XAI: add XGB/LGBM (TreeExplainer supports them), disk fallback like `decision_service`, fix `update_shap_path` filter and `target_column` bug.
11. Deprecation cleanup: pydantic `ConfigDict`; case-insensitive extensions.
12. Test infra: add pytest-cov; make `test_integration.py` skip cleanly when no server (fix current collection error).

### Optional Improvements
13. Hyperparameter tuning in AutoML (small RandomizedSearch per candidate).
14. Stratified split, sklearn `Pipeline`/`ColumnTransformer` (fixes leakage risk from manual scaling — scaler appears to be fitted before `train_test_split` → **data leakage** — worth verifying and fixing).
15. Persist chat history (DB table) + Document table wiring; "upload documents first" UX.
16. ROC/PR curves; charts library in frontend.
17. Pipeline should write DatasetVersion (consistency with cleaning).
18. Fix `get_report_path` sanitize mismatch; honor `model_id`.

### Future Production Features
19. Docker Compose (app + PG + Ollama), CI pipeline, rate limiting/body-size middleware, HTTPS/cookie sessions, object storage for uploads, Redis task queue for training jobs, per-tenant isolation, model registry versioning, monitoring/health depth.

---

## 30. Recommended Next Development Phase (NOT implemented)

```
PHASE 9 — "Solid Foundation": Reliability + Security + UI Gap-Closure
Goal:        Make the working 60% restart-proof and safe, and expose the
             already-tested backend to the UI.
Scope:
  1. DataFrame persistence/reload layer (dataset_service.get_df(id): memory → file)
  2. Upload hardening (sanitize, size cap, validate-before-write)
  3. Save artifacts for /models/train + /compare; XAI disk fallback
  4. Fix AutoML run_id, shap_path filter, target_column, report prefix match
  5. Generic error responses + logger.exception (remove 36 str(e))
  6. Frontend: Reports page (download), Cleaning+Quality flow, Explainability panel
  7. Delete dead modules (§26.3) + dead settings; ConfigDict migration
  8. pytest-cov baseline; integration test skip-guard
Files likely involved:
  backend/services/dataset_service.py, backend/api/v1/{datasets,models,automl}.py,
  backend/services/{automl_service,xai_service,report_service}.py,
  backend/db/repositories/model_metadata_repo.py, backend/config.py,
  frontend/js/{api.js, app.js}, frontend/js/pages/{new reports, cleaning}.js,
  tests/*
Dependencies: none new (stdlib + existing libs)
Acceptance criteria:
  - Restart server → previously uploaded dataset still previewable/EDA-able
  - Uploaded filename "../../x.csv" cannot escape uploads/
  - GET /api/automl/{run_id} returns 200 for a fresh run
  - After restart, XAI works for an AutoML model from disk
  - No endpoint returns raw str(e); error logs contain stack traces
  - Reports downloadable from UI; cleaning runnable from UI
  - pytest: ≥182 passing with cov report; integration suite skips w/o server
Tests required: extend test_automl (GET run), test_model_storage (train persists),
  new test_upload_security.py, test_restart_reload.py, report/cleaning UI smoke via API
```

---

## 31. Final Project Summary

| Field | Value |
|---|---|
| **Project** | DataPilot AI v3.0.0 — data-to-decision ML platform |
| **Purpose** | Upload data → clean → AutoML → explain → business risk/recommendations → reports + RAG copilot |
| **Frontend** | Vanilla JS hash-SPA, 6 pages, no build system, 11/46 endpoints consumed |
| **Backend** | FastAPI, 16 routers / 46 endpoints, 14 services, 14 core engines |
| **Database** | PostgreSQL (SQLite fallback), SQLAlchemy 2.0, Alembic head `e5f6a7b8c9d0`, 7 tables (3 never written) |
| **ML** | 19 algorithm slots (8 clf + 9 reg base, ±XGB/LGBM), manual preprocessing, split 0.2/rs42, CV5, **no tuning** |
| **AutoML** | Detect → train-all → rank by accuracy/r² → joblib + DB; GET run broken |
| **XAI** | SHAP Tree/Linear/Kernel; global+local; JSON artifacts; XGB/LGBM unsupported |
| **Decision Intelligence** | risk = 0.5(1−p)+0.3·unc+0.2·outlier → LOW/MED/HIGH/CRITICAL; 5 recommendation types; what-if/compare/summary (not persisted) |
| **RAG** | PyMuPDF → 1000/200 chunks → all-MiniLM-L6-v2 → Chroma `datapilot_docs` (storage/vectorstore) → top-5 → grounded Ollama → `[Source: file, page]` |
| **LLM** | Ollama `gemma3:4b-it-q4_K_M` (60s), optional Groq (30s, rule-fallback) |
| **Vector DB** | Chroma PersistentClient (project-local) |
| **Reports** | JSON (9 sections) + PDF ReportLab (8 sections) → `storage/reports/` |
| **Testing** | pytest — **182 passed, 1 skipped** (this run); 34-endpoint integration suite (server-gated); no coverage tooling |
| **Authentication** | **None** |
| **Redis** | Not present |
| **Docker** | None in repo (Postgres runs as a manually-started container) |
| **Maturity** | Backend-heavy functional MVP; restart-unsafe state, security-critical gaps, UI covers ~24% of endpoints |
| **Major limitations** | no auth; in-memory primary state; AutoML GET broken; models from /train not persisted; 35 endpoints UI-less; XSS/upload-traversal; dead tables/code |
| **Recommended next phase** | **Phase 9 "Solid Foundation"** (§30): persistence/reload, upload hardening, artifact persistence, bug-fix batch, error-handling sweep, Reports+Cleaning+XAI UI, dead-code removal |

---

AUDIT COMPLETE

- **Repository:** `https://github.com/satyam302004/datapilot` (local project: `D:\Programming\Projects\Datapilot`, monorepo root `D:\Programming`)
- **Branch:** `feature/datapilot-foundation`
- **Commit:** `54e548f684bc63e244d557b031b33b472abd13dc` (121 tracked files)
- **Backend:** FastAPI — 16 routers, 46 endpoints, 14 services, 14 core engines, lifespan + CORS-only middleware
- **Frontend:** Vanilla JS SPA — 6 pages, hash router, no build system, 11 endpoints consumed
- **Database:** PostgreSQL (SQLite fallback) + SQLAlchemy 2.0 + Alembic (`e5f6a7b8c9d0`), 7 tables (users/documents/decision_scenarios never written)
- **ML:** scikit-learn/XGBoost/LightGBM — 8 clf + 9 reg (+2 optional), manual preprocessing, no tuning
- **AutoML:** train-all + rank by accuracy/r², joblib artifacts; `GET /automl/{run_id}` always 404
- **XAI:** SHAP (Tree/Linear/Kernel), global+local JSON artifacts; XGB/LGBM unsupported; persistence bugs
- **Decision Intelligence:** 6 endpoints — risk formula, 5 rec types, what-if, summary; scenarios not persisted; no UI
- **RAG/Copilot:** PyMuPDF → 1000/200 chunks → all-MiniLM-L6-v2 → Chroma `datapilot_docs` → Ollama `gemma3:4b` w/ per-sentence grounding + source attribution; CLEANchatbot pipeline integrated (provenance mapped §15)
- **Business Dashboard:** 10 API endpoints, KPI/status/executive summary; zero frontend
- **Reports:** JSON (9 sections) + ReportLab PDF (8 sections) → `storage/reports/`; no UI
- **Tests:** `pytest -q` → **182 passed, 1 skipped, 1 error** (integration suite needs a live server — not started per constraints); 12 unit test files, 34-endpoint integration file
- **Security:** CRITICAL — no auth, upload path traversal, unlimited upload size, stored XSS; HIGH — 36× error-detail leakage, no rate limits, `0.0.0.0` bind, CORS wildcard-with-credentials footgun, prompt injection; INFO/OK — no SQL/command injection, `.env` gitignored, outbound timeouts set
- **Major Missing Components:** authentication, frontend for 35 endpoints, hyperparameter tuning, Redis, Docker/CI assets, model persistence for `/models/train`, Document/DecisionScenario persistence
- **Major Technical Debt:** in-memory primary state (restart wipes datasets/models), dead modules (`experiment_tracker`, `evaluation_service`, `decision_repo`, `document_repo`, 5 dead settings), broken AutoML GET + XAI persistence filters, ID-width inconsistencies (8 vs 12), inconsistent persistence policy across features
- **Recommended Next Phase:** **Phase 9 "Solid Foundation"** — reload layer, upload hardening, artifact persistence, bug-fix batch, error-handling sweep, Reports/Cleaning/Explainability UI, dead-code purge (§30)

**No code changes were made.**