# Brasswork Makerspace — System Design (`DESIGN.md`)

**Core Principle:** *AI drafts. A human decides.*

---

## 1. How It Works & Data Flow

The platform separates **deterministic eligibility verification**, **AI-assisted note drafting**, and **human decision recording** into three isolated stages:

```text
data/applications.jsonl + data/areas.json
   │
   ├──► 1. Ingestion & Validation (validator.py) ──────────► output/rejected.csv
   │       Line-by-line JSON parsing; preserves line numbers.
   │
   ├──► 2. Deduplication (deduplicator.py) ────────────────► output/superseded.csv
   │       Normalizes contact info; latest submission wins.
   │
   ├──► 3. Deterministic Rules Engine (rules_engine.py) ───► output/rule_checks.csv
   │       Pure Python checks vs 2026-12-01 & zoneinfo.
   │
   └──► 4. Reviewer Draft Service (draft_service.py) ──────► output/drafts.jsonl
           OpenAI-compatible LLM or --offline fallback + verbatim guardrails.
                                                                     │
   ┌─────────────────────────────────────────────────────────────────┘
   ▼
FastAPI Backend + SQLite (brasswork.db) ◄──► Next.js Review Web App
   │  Reads immutable application/rules/draft artifacts
   └── Appends staff decisions only (never mutates AI drafts) ──► decisions.csv
```

1. **Ingestion (`validator.py`)**: Reads `applications.jsonl` one line at a time so one malformed line (`APP-40318` on line 156) or missing-field record (`APP-99744` missing contact, `APP-99745` missing requested areas) never halts the run.
2. **Deduplication (`deduplicator.py`)**: Normalizes emails (lowercasing and stripping invisible Unicode `Cf` characters such as `\u200b` in `APP-24485`), phones (stripping `+91`/`0` prefixes and formatting), and names. To avoid falsely merging distinct family members who share a household email (`kulkarni.family@example.net` for Kiran and Divya Kulkarni), records are merged only when normalized contact matches **and** date-of-birth does not conflict **and** normalized names agree.
3. **Deterministic Rules Engine (`rules_engine.py`)**: Evaluates `area_open`, `age` (exact calendar age as of `2026-12-01` plus `guardian_below` check), `induction` (valid within 12 months, i.e., `>= 2025-12-01`), and `availability` (converts both applicant `windows` and `open_slots` to UTC over a canonical 3-week span around `2026-12-01` via `zoneinfo`, requiring `>= 60` minutes overlap and handling `00:00`/overnight slots). Closed (`LASER`) and unknown (`ROBOTICS`) areas emit only `area_open = fail`.
4. **Drafting & Guardrails (`llm_service.py`, `offline_service.py`, `draft_guardrails.py`)**: Generates Pydantic-validated drafts (`ApplicationDraft`), verifies every `evidence` quote is a verbatim substring of the original field, strips unsupported tags, and enforces `needs_review = true` on prompt-injection attempts (`APP-62005`), non-English text, empty/emoji-only fields, and rule discrepancies.

---

## 2. What Is Sent to the LLM — and What Is Deliberately Excluded

### Sent to the LLM (`build_minimized_user_prompt`)
- `application_id`
- `requested_areas` and the workshop area catalog (`area_id`, `name`, `status`)
- Deterministic rule outcomes (read-only context so the model can draft relevant staff questions)
- Unstructured text fields (`experience`, `project_idea`, `availability.notes`) wrapped inside `<untrusted_applicant_text>` delimiters

### Deliberately Excluded (Never Sent)
- **Personally Identifiable Information (PII)**: `applicant.name`, `email`, `phone`, `date_of_birth`, `stated_age`
- **Third-Party Contact Data**: `guardian` details and `emergency_contact` name/phone/relationship
- **Raw Submission Metadata**: `submitted_at`, `channel`, raw availability schedules

**Why:** Tagging skills, summarizing project intent, quoting verbatim phrases, and raising follow-up questions depend strictly on project/experience text and workshop area capabilities. Excluding PII minimizes third-party data exposure and prevents demographic bias from influencing AI-drafted notes.

---

## 3. What Remains Strictly a Human Decision

The AI never computes rule outcomes (`pass`/`fail`/`unclear`) and never selects, recommends, or records an application decision. In the web application (`DecisionPanel.tsx`) and backend (`api/decisions.py`), only a human reviewer can choose **Book an induction**, **Ask for more information** (with required prompt), or **Decline** (with required reason) after confirming in a modal dialog. Decisions are stored append-only in SQLite (`decision_records`) with full chronological history, completely separate from `drafts.jsonl`.

---

## 4. Known Limitations & Assumptions

- **Single Reference Date**: Rules evaluate ages and induction expiry relative to `2026-12-01` (`areas.json` `as_of`) rather than the host clock.
- **Exact Duplicate `application_id`**: Identical re-exported IDs (e.g., `APP-41327` on lines 32 and 70) are collapsed to one record without emitting a self-referential row in `superseded.csv`.
- **Free-Text Availability**: Notes such as `"weekday evenings"` (`APP-62513`) without structured windows are flagged `unclear` for human follow-up rather than guessed.
- **Offline Evaluation Baseline**: Included `output/drafts.jsonl` and `output/eval.md` were generated using deterministic offline drafting (`--offline`) because no external hosted LLM API key or local Ollama runtime is provisioned in this environment; evaluators can run online drafting by configuring `LLM_BASE_URL`, `LLM_MODEL`, and `LLM_API_KEY` in `.env`.
- **No Built-In Staff Authentication**: Designed for local single-team review; production deployment would require SSO/authentication and multi-user attribution on `decision_records`.
