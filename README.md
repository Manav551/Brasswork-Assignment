# Brasswork | Intelligent Application Review

**AI-assisted application review and human decision-support platform for Brasswork Makerspace.**

> **Core Principle:** **AI drafts. A human decides.**  
> Nothing in this platform computes eligibility with an LLM or makes a final decision about an applicant.

---

## Overview & Features

1. **Resilient CLI Data Pipeline (`scripts/run_pipeline.py`)**
   - Reads `applications.jsonl` line-by-line without stopping on malformed JSON or missing required fields (`output/rejected.csv`).
   - Conservative contact normalization (case, formatting, invisible Unicode `Cf` stripping) and family-safe deduplication (`output/superseded.csv`).
   - Deterministic Python rules engine evaluating `area_open`, `age` + `guardian_below` (as of `2026-12-01`), 12-month `induction` validity, and `zoneinfo`-converted `availability` `>= 60` min overlap (`output/rule_checks.csv`).
   - OpenAI-compatible LLM drafting + deterministic `--offline` fallback (`output/drafts.jsonl`) with Pydantic validation, PII exclusion, prompt-injection detection, and verbatim evidence verification.
2. **Review Web Application (`Brasswork | Intelligent Application Review`)**
   - **Overview**: Live KPIs, area demand, channel breakdown, rule-check distribution, recent applications, and recent decisions.
   - **Applications**: Searchable, filterable, sortable, paginated queue.
   - **Application Detail**: Strictly separated **A. Original Application**, **B. Deterministic Rule Results**, **C. AI-Generated Reviewer Draft** (with explicit disclaimer), and **D. Human Staff Decision** + **Chronological History**.
   - **Rule Checks Explorer**, **AI Insights**, **Decisions Log + Formula-Safe CSV Export (`decisions.csv`)**, **Analytics**, and **Settings & Pipeline Control**.
3. **Programmatic Drafting Evaluation (`scripts/evaluate.py`)**
   - Evaluates tags, `needs_review` accuracy/confusion matrix, error analysis, cross-run consistency, and latency against `data/labelled_sample.jsonl` (`output/eval.md`).

---

## Tech Stack

- **Backend**: Python 3.11+, FastAPI, Pydantic v2, SQLAlchemy 2.x, SQLite, `httpx`, `zoneinfo` + `tzdata`, `pytest`
- **Frontend**: Next.js 14 (App Router), React 18, TypeScript, Tailwind CSS, Lucide React, Recharts
- **AI Integration**: OpenAI-compatible `/chat/completions` (`LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_KEY`) + deterministic offline mode

---

## Project Structure

```text
├── backend/
│   ├── app/
│   │   ├── api/            # applications, decisions, analytics, exports, pipeline routers
│   │   ├── core/           # validator, deduplicator, rules_engine, pipeline, evaluator
│   │   ├── database/       # SQLAlchemy session & SQLite initialization
│   │   ├── models/         # Append-only DecisionRecord ORM model
│   │   ├── schemas/        # Pydantic draft & API schemas
│   │   ├── services/       # llm_service, offline_service, draft_guardrails, dataset_store
│   │   ├── utils/          # normalization & CSV formula-injection safety
│   │   ├── config.py
│   │   └── main.py
│   ├── tests/              # pytest unit, API, decision, and e2e integration suite
│   ├── pytest.ini
│   └── requirements.txt
├── frontend/
│   ├── app/                # Next.js pages (Overview, Applications, [id], Rule Checks, AI Insights, Decisions, Analytics, Settings)
│   ├── components/         # layout/SidebarShell.tsx, DecisionPanel.tsx, StatusBadges.tsx, ui/ primitives
│   ├── lib/                # Typed API client & formatters
│   └── types/              # TypeScript interfaces
├── data/                   # Supplied read-only assignment dataset
├── output/                 # Generated pipeline & evaluation artifacts
├── scripts/
│   ├── run_pipeline.py
│   └── evaluate.py
├── .env.example
├── docker-compose.yml
├── run.sh                  # One-command startup (macOS / Linux)
├── run.ps1                 # One-command startup (Windows PowerShell)
├── DESIGN.md
├── AI_LOG.md
└── CHANGELOG.md
```

---

## Prerequisites & Installation

- **Python** 3.11+
- **Node.js** 18+ (or 20+ / 24+) and **npm**

```bash
# 1. Clone repository
git clone https://github.com/Manav551/Brasswork-Assignment-.git
cd Brasswork-Assignment-

# 2. Install Python dependencies (recommended inside a virtualenv)
python -m venv .venv
# Linux/macOS:
source .venv/bin/activate
# Windows PowerShell:
# .\.venv\Scripts\Activate.ps1
pip install -r backend/requirements.txt

# 3. Install frontend dependencies
cd frontend
npm install
cd ..
```

---

## Environment Configuration

Copy `.env.example` to `.env` (never commit `.env`):

```bash
cp .env.example .env
```

Set the three OpenAI-compatible variables when running online LLM drafting:

```env
LLM_BASE_URL=https://api.groq.com/openai/v1
LLM_MODEL=llama-3.3-70b-versatile
LLM_API_KEY=your_api_key_here
```

Compatible providers include **Groq**, **OpenAI**, **OpenRouter**, **Gemini (OpenAI-compatible endpoint)**, **Ollama** (`http://localhost:11434/v1`), **LM Studio** (`http://localhost:1234/v1`), and **llama.cpp**. Local runtimes do not require an API key.

### Rate-Limit & Request Pacing Configuration

- `LLM_REQUEST_DELAY_SECONDS` (optional, default: `0.0`): Minimum delay in seconds between consecutive LLM API requests to avoid hitting free-tier rate limits.
- **`HTTP 429` `Retry-After` handling**: When a provider returns `HTTP 429`, `LLMClient` automatically parses the `Retry-After` response header or retry delay hint in the response body (clamped to `1–65s`, falling back to progressive backoff) for up to `5` rate-limit retries (`llm_max_rate_limit_retries=5`).

---

## Running the CLI Pipeline

### Offline Mode (Zero network calls, no API key required)

```bash
python scripts/run_pipeline.py --input data --output output --offline
```

### Online LLM Mode (Uses `LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_KEY`)

```bash
python scripts/run_pipeline.py --input data --output output
```

### Output Files Generated in `output/`

| File | Description |
| --- | --- |
| `rejected.csv` | `line_number,application_id,reason` for malformed/incomplete lines (1-based line numbers). |
| `superseded.csv` | `application_id,replaced_by` for earlier duplicate submissions replaced by a person's latest submission. |
| `rule_checks.csv` | `application_id,area_id,check,result,detail` for `area_open`, `age`, `induction`, `availability`. |
| `drafts.jsonl` | One JSON object per current application matching the assignment schema (`drafted_by`: `llm` or `offline`; submitted file contains `194` `gemini-3.5-flash-lite` drafts + `11` `offline` fallbacks). |
| `eval.md` | Evaluation report generated by `scripts/evaluate.py` against `data/labelled_sample.jsonl` (submitted file is the deterministic `--offline` baseline). |

---

## Starting the Review Web Application

### One-Command Startup

- **macOS / Linux / Git Bash:**
  ```bash
  ./run.sh
  ```
- **Windows PowerShell:**
  ```powershell
  .\run.ps1
  ```
- **Docker Compose:**
  ```bash
  docker compose up
  ```

### Individual Development Servers

**Backend (FastAPI):**
```bash
cd backend
uvicorn app.main:app --reload --port 8000
```

**Frontend (Next.js):**
```bash
cd frontend
npm run dev
```

- **Web App:** http://localhost:3000  
- **Backend API:** http://localhost:8000  
- **Swagger / OpenAPI Docs:** http://localhost:8000/docs  

---

## Running Evaluation & Automated Tests

### AI / Offline Drafting Evaluation

```bash
# Uses configured LLM env vars, or auto-selects offline mode if unset
python scripts/evaluate.py --input data/labelled_sample.jsonl --output output/eval.md

# Explicit offline evaluation
python scripts/evaluate.py --input data/labelled_sample.jsonl --output output/eval.md --offline --runs 3
```

### Automated Test Suite

```bash
# Backend unit, rules, AI guardrail, API, decision history, and end-to-end integration tests
pytest backend/tests -v

# Frontend production type-check & build verification
cd frontend
npm run build
```

---

## Model & Provider Notes

- **Submitted Pipeline Output (`output/drafts.jsonl`)**: Generated in online LLM mode (`python scripts/run_pipeline.py --input data --output output`) using **`gemini-3.5-flash-lite`** via Gemini's OpenAI-compatible endpoint (`https://generativelanguage.googleapis.com/v1beta/openai/`). Out of `205` current applications, **`194` drafts** were generated by Gemini (`drafted_by: "llm"`, `model: "gemini-3.5-flash-lite"`) and **`11` drafts** fell back explicitly to the deterministic offline drafter (`drafted_by: "offline"`, `model: ""`) after retries due to upstream `HTTP 503` high-demand errors.
- **Evaluation Baseline (`output/eval.md`)**: Generated separately by `scripts/evaluate.py` in deterministic `--offline` mode on `data/labelled_sample.jsonl` (`Evaluation Mode: offline`, `Model: (none - deterministic offline fallback)`), achieving **28/30 (93.3%) exact tag-set match**, **0.977 micro F1**, and **100.0% `needs_review` accuracy** at **0.414 ms** average latency per draft (across 3 runs). This report evaluates the deterministic offline drafter, not the online Gemini model.
- **Reviewer Endpoint Configuration**: When evaluators configure `LLM_BASE_URL`, `LLM_MODEL`, and `LLM_API_KEY`, both `scripts/run_pipeline.py` and `scripts/evaluate.py` immediately switch to the configured OpenAI-compatible model while preserving all PII exclusion, prompt-injection defense, and verbatim evidence guardrails.

---

## Releases

- **`v0.1`**: Initial end-to-end offline milestone — resilient JSONL ingestion/validation, conservative deduplication, deterministic workshop rules engine, deterministic offline reviewer drafting, and AI guardrails (`rejected.csv`, `superseded.csv`, `rule_checks.csv`, `drafts.jsonl`).
- **`v1.0`**: Final release — added the FastAPI backend, Next.js review dashboard, append-only human decision persistence and `decisions.csv` export, programmatic evaluation (`scripts/evaluate.py`), integration tests, startup scripts (`run.sh`, `run.ps1`, `docker-compose.yml`), and documentation.

---

## Demo Video (Screen Recording)

- [Watch Project Demo (Google Drive)](https://drive.google.com/file/d/1UEzaZV3W8QXyYe7_n51NzV6hE-q5Rhym/view?usp=sharing) — screen recording demonstrating the Brasswork review web application in use.

---

## Known Limitations

- Rules evaluate age and 12-month induction validity against the dataset reference date `2026-12-01` (`areas.json`).
- Unstructured availability notes without structured windows (e.g., `"weekday evenings"`) are intentionally marked `unclear` for staff follow-up.
- Single-team local review mode (no built-in SSO/user login).
- See [DESIGN.md](DESIGN.md) and [AI_LOG.md](AI_LOG.md) for architecture tradeoffs and engineering notes.
