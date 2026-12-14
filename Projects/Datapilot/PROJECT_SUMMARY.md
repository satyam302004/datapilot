# DataPilot AI — Project Summary

**One-liner:** End-to-end data intelligence platform — upload a dataset, clean it, train/compare ML models (or let AutoML pick one), get SHAP explainability + business-decision insights, and ask a local LLM copilot about any of it. FastAPI backend, vanilla-JS SPA frontend, runs fully offline/local.

Branch: `feature/datapilot-foundation`. For the exhaustive file-by-file structure, API table, and DB schema, see `README.md` — this doc is the "what is this, what state is it in, how do I actually run it on this machine" summary, kept current with the latest working session.

---

## 1. What it does

| Area | Capability |
|---|---|
| **Data** | Upload CSV/Excel or load 6 built-in sklearn samples (iris, wine, breast_cancer, diabetes, titanic, retail_sales); auto-EDA, quality scoring (0–100), cleaning (fill/drop/encode/scale), column profiling |
| **ML** | 10 classifiers + 9 regressors (RF, XGBoost, LightGBM, SVM, KNN, etc.); manual train/compare, or AutoML (auto problem-type detection, model ranking, optional hyperparameter tuning via sklearn `Pipeline` — no train/test leakage) |
| **Explainability** | SHAP global + local explanations (Tree/Linear/Kernel explainers) |
| **Decision Intelligence** | Risk scoring, what-if analysis, saved scenarios, rule-based recommendations |
| **Business Dashboard** | KPIs, data-health score, model performance, prediction distribution, POSITIVE/NEGATIVE decision verdict with rationale |
| **Reports** | JSON + PDF report generation per dataset |
| **AI Copilot** | RAG chat over your dataset/experiments/uploaded PDFs, backed by a local Ollama model, with a rule-based fallback if Ollama's down |

## 2. Tech stack (as actually running, not aspirational)

- **Backend:** FastAPI + Uvicorn, Python 3.12, SQLAlchemy 2.x + Alembic
- **DB:** PostgreSQL if reachable at `localhost:5432`, else **automatic SQLite fallback** (no Postgres is running on this machine right now — SQLite is what's actually in use)
- **ML:** scikit-learn, XGBoost, LightGBM, SHAP
- **RAG:** ChromaDB + Sentence Transformers (`all-MiniLM-L6-v2`) + PyMuPDF for PDF ingestion
- **LLM:** Ollama, local, model configured via `.env` → `OLLAMA_MODEL` (currently `qwen3.5:2b`, chosen because it was already pulled and is fast with `think:false` — see §4). Groq is wired as an optional cloud fallback (no key configured locally).
- **Frontend:** vanilla JS SPA (no framework/build step), CSS3 glassmorphism theme
- **Runtime environment:** backend + Ollama both run **inside WSL2** (`Ubuntu-24.04`), not native Windows — native Windows Python is blocked here by Smart App Control for the ML library DLLs. Windows reaches both over `localhost` via WSL2's automatic port forwarding.

## 3. How to run it

```
Start DataPilot.bat         (double-click)  — or —
.\start_project.ps1         (PowerShell)
.\start_project.ps1 -Stop   (stop both services)
```

The script boots the WSL VM if needed, starts Ollama + the FastAPI backend inside it as persistently-attached hidden processes, pulls the configured Ollama model if missing, waits for health, and opens `http://localhost:8000`. `.env` (gitignored, local-only) holds `OLLAMA_MODEL` and other runtime config — copy `.env.example` if it's ever missing.

## 4. Recent work (this session)

Three real, previously-undiagnosed bugs were found and fixed, plus a UI usability pass:

1. **UI simplification** — added a Simple/Advanced mode toggle. Simple mode collapses Pipeline/Compare/AutoML into one guided "Build Model" wizard (`frontend/js/pages/build.js`) with plain-language results; Advanced mode keeps the full original nav. Also fixed a real pre-existing bug where the target-column dropdown rendered `[object Object]` instead of the column name (`automl.js`, `build.js`).
2. **WSL2 idle-shutdown killing the server** — WSL2 tears down its whole VM a few seconds after the last attached `wsl.exe` process detaches, silently killing anything started with `nohup ... & disown`. Fixed by launching Ollama and the backend as their own hidden, persistently-attached `wsl.exe` processes (`exec` so the service *is* the attached process) in `start_project.ps1`.
3. **Missing `.env` → wrong/unpulled Ollama model** — no `.env` existed, so the backend defaulted to a model that was never pulled, and the Copilot silently failed. Fixed by creating `.env` pointing at an already-pulled model.
4. **Ollama "think" mode inflating chat latency 10-20x** — `qwen3.5` models default to a hidden chain-of-thought pass that turned trivial chat replies into 60–200s+ timeouts, independent of model size or hardware (confirmed GPU/CPU/RAM were never the bottleneck). Fixed with `"think": false` in the Ollama request payload (`backend/core/rag/generator.py`). Verified round-trip latency: ~1.6–2.7s warm, correct answers.
5. **Startup-script cold-boot timing** — a true cold WSL boot (VM fully idled out) can take several minutes for Ollama + backend to come up; the script's original wait windows were too short and printed scary "FAILED" messages even when the service came up fine moments later. Reworded those messages to "still starting, cold boot can take a few minutes" instead of implying breakage.

All verified live against the running server (not just read from code): full sample-load → columns → AutoML run → business-dashboard-decision → copilot-chat pipeline tested end-to-end, matching exactly what the frontend wizard calls.

Committed as `972e265`.

6. **Wired a real Groq fallback into the live chat path** — `GROQ_API_KEY` existed in config but the only code that ever called Groq (`ai_copilot.py`) was unreachable from the actual `/api/copilot/chat` flow, because `generate_answer()` (`backend/core/rag/generator.py`) swallows every Ollama failure into a canned "AI unavailable" message instead of raising. Added a real `_call_groq()` fallback inside `generate_answer()` itself: if `_call_ollama` fails and `GROQ_API_KEY` is set, it now retries the same grounded prompt against Groq's `llama-3.3-70b-versatile` before giving up. This is what makes a production deploy with no Ollama actually answer chat questions instead of always returning "Ollama is down." Verified: all 74 existing copilot/RAG tests still pass.

## 7. Going live (deployment plan)

Decision: deploy on **Render** (PaaS), using **Groq's cloud API** for the AI Copilot instead of self-hosting Ollama (lighter, cheaper service; Ollama doesn't make sense on a small PaaS instance).

- `render.yaml` (Blueprint) added: one `datapilot-db` free Postgres + one `datapilot-ai` web service built straight from the existing `Dockerfile`. `DATABASE_URL` is wired automatically from the Render Postgres instance; `GROQ_API_KEY` is a dashboard secret (not committed); `CORS_ORIGINS` defaults to the service's own Render URL.
- No Ollama runs in production — `OLLAMA_BASE_URL` is left at its unreachable default on purpose, so every chat call fails over to Groq automatically (see §6).

**To actually go live:**
1. Get a free Groq API key: https://console.groq.com/keys
2. Push this repo to GitHub (if not already) and connect it at https://dashboard.render.com → New → Blueprint, pointing at this repo (`render.yaml` is auto-detected).
3. After the service is created, set `GROQ_API_KEY` in Render's dashboard (Environment tab) — it's intentionally left as a secret placeholder in `render.yaml`.
4. Render builds the `Dockerfile`, provisions Postgres, runs the app. No manual migration step needed — `backend/main.py`'s startup lifespan calls `Base.metadata.create_all()` and creates all tables automatically on first boot.
5. Note Render's free tier: the web service spins down after 15 min idle (first request after that is slow — cold start) and the free Postgres database expires after 90 days. Fine for a demo/live link; upgrade to a paid plan for anything long-term.

## 5. Known limitations (current, not aspirational)

- In-memory DataFrames/models are lost on backend restart; metadata persists in the DB (SQLite right now).
- No authentication (User model exists, no login wired up).
- Everything runs synchronously — no background job queue.
- Ollama/WSL cold-boot time is inherently variable (can be ~3s if warm, several minutes if the VM fully idled out) — this is a real environment constraint, not something the script can eliminate, only communicate better.
- RAG document ingestion is PDF-only.
- No Postgres running locally at the moment — SQLite fallback is what's actually persisting data on this machine.

## 6. Earlier project history (prior sessions, for context)

Chronologically: AI Copilot + RAG tests → Business Decision Dashboard/Reports → security vulnerability fixes → SQLite-fallback/preflight/auto-clean merge → README rewrite → 34-endpoint integration tests → Copilot context-aware routing → Compare Models + Data page rewrites → reliability hardening (restart-safe datasets, upload hardening) → security sweep (XSS, CORS, RAG injection guard) → AutoML/Business Dashboard/Explainability/Reports wired into the SPA → dead-code removal + pydantic migration + test coverage → train/test leakage fix via sklearn `Pipeline` + hyperparameter tuning → Dockerfile/docker-compose/CI workflow → **this session's UI simplification + startup/Ollama fixes**.
