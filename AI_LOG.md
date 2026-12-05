# AI Engineering Log (`AI_LOG.md`)

## Tools Used

- **Antigravity AI Coding Assistant (Google Deepmind)**: Used for codebase architecture design, Python data pipeline & deterministic rules implementation, FastAPI REST API scaffolding, Next.js/Tailwind dashboard components, pytest test authoring, and documentation drafting.
- **Offline Deterministic Fallback (`offline_service.py`)**: Used for reproducible zero-network reviewer draft generation and baseline evaluation (`output/eval.md`).

All code, rules, edge cases, and outputs were inspected and verified directly against the supplied `data/` files and automated `pytest` + `next build` runs.

---

## Genuine Mistakes / Adjustments Caught During Development

### 1. Overly Broad Email Deduplication Risk & Invisible Unicode Characters
- **What went wrong:** A standard contact-matching deduplicator groups applications whenever normalized `email` or `phone` matches.
- **How it was caught:** Inspecting `data/applications.jsonl` before finalizing `deduplicator.py` revealed two hidden edge cases:
  1. Lines 58 (`APP-62677`, Kiran Kulkarni, DOB `2011-03-23`) and 135 (`APP-92817`, Divya Kulkarni, DOB `2013-09-29`) share the exact family email `kulkarni.family@example.net` with different phones and DOBs—naive email-only matching would have silently erased Kiran's application.
  2. Line 53 (`APP-24485`, Zoya Menon) contained an invisible Unicode zero-width space `\u200b` inside `ZOYA.MENON66\u200b@EXAMPLE.COM`, which caused simple `.lower().strip()` normalization to miss the duplicate against line 92 (`APP-76366`).
- **How it was corrected:** Added `unicodedata.category(c) != "Cf"` stripping in `utils/normalization.py` and added a conservative identity guard in `deduplicator.py` requiring non-conflicting DOB and matching normalized names before merging records sharing a contact channel, verified with dedicated unit tests in `test_pipeline.py`.

### 2. Pipeline Test Fixture Missing `areas.json` After Rules Engine Integration
- **What went wrong:** When `rules_engine.py` was wired into `pipeline.py` on `feature/rules-engine`, `run_pipeline()` required `areas.json` inside `input_dir`.
- **How it was caught:** Running `pytest backend/tests -v` immediately failed all three existing tests in `test_pipeline.py` with `FileNotFoundError: Missing input file: .../areas.json`, because Branch 1's isolated `tmp_path` fixtures only wrote `applications.jsonl`.
- **How it was corrected:** Updated `_write_jsonl()` in `backend/tests/test_pipeline.py` to copy `data/areas.json` into the temporary input directory and re-ran `pytest`, confirming all 7 tests passed.

### 3. FastAPI Router Precedence & Offline Next.js Font/Build Pitfalls
- **What went wrong:**
  1. In FastAPI, registering `GET /api/decisions/{application_id}/history` before `GET /api/decisions/export` risks route-matching ambiguity if a dynamic `{application_id}` route precedes static paths.
  2. Initial Next.js layout planning considered `next/font/google` (`Inter`), which fetches font assets over the network at build time and breaks clean offline builds; additionally, running `TestClient(app)` inside the restricted Windows sandbox hung in `asyncio.ProactorEventLoop._make_self_pipe` (`socketpair`).
- **How it was caught:** Caught the `TestClient` sandbox socket hang via a 10-second `faulthandler` stack trace, and caught router ordering during `api/exports.py` review.
- **How it was corrected:** Registered `exports.router` before `decisions.router` in `backend/app/main.py`, switched `frontend/app/layout.tsx` / `globals.css` to an offline-safe system sans/monospace stack so `npm run build` succeeds without external network calls, and verified all 17 `pytest` tests + `next build`.
