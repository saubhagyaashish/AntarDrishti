# AntarDrishti (अंतर्दृष्टि) — Backend

Vedic astrology + palmistry backend API. Computes real sidereal birth
charts (planets, houses, nakshatra, Vimshottari Dasha, yogas), extracts
birth data from kundali screenshots and palm-line features from photos
via vision LLMs, and generates personalized topic-based readings —
gated behind a day-pass/subscription/credit entitlement system with
Razorpay payments.

For the full architecture, data model, and product rationale, see
[`../PROJECT.md`](../PROJECT.md). For the phased build history and
verified findings for every piece below, see the living implementation
plan (not committed to this repo — ask whoever has it).

## Status

All of Phases 0–7 are built and live-verified against real
Postgres/Redis/MinIO (not mocks): chart calculation, profile/auth,
entitlement + payments, reading generation, OCR ingestion + palm
analysis, hardening (structured logging, DPDP self-serve deletion,
cost tracking), and the free teaser tier. 127/127 tests passing.

Remaining scope is PROJECT.md §12's product-level roadmap (follow-up
chat, kundali matching, daily horoscope notifications, rewarded-video
unlock, PDF export, a custom palm-line ML model, B2B licensing,
multi-language expansion) — none of it started yet.

## Tech stack

- **API**: FastAPI (async), Uvicorn
- **DB**: PostgreSQL + SQLAlchemy (async ORM) + Alembic migrations
- **Cache / queue**: Redis, RQ (background jobs — LLM calls run off
  the request thread)
- **Object storage**: MinIO (S3-compatible; any real S3-compatible
  provider works in production via `CORE_S3_*` config, no code change)
- **Chart math**: Skyfield (MIT) + JPL DE421 ephemeris + independently
  published astronomical formulas (Meeus, Lieske 1976) — deliberately
  **not** `pyswisseph` (AGPL-3.0) as a runtime dependency; see
  [Note on Swiss Ephemeris](#note-on-swiss-ephemeris-pyswisseph) below
- **Vision/LLM**: Anthropic and Ollama Cloud, provider-swappable per
  role (extraction / narrative / teaser) via config, no code change
- **Palm pre-filter**: MediaPipe Hand Landmarker (free, local, runs
  before any paid vision-LLM call)
- **Auth**: Argon2id password hashing, JWT access/refresh tokens
- **Payments**: Razorpay (checkout + signature-verified webhooks)
- **Logging**: structlog (JSON in prod, console in dev), per-request
  correlation IDs
- **Config**: `pydantic-settings`, one domain-scoped class per phase,
  composed into a single `Settings` — every tunable lives in config,
  nothing hardcoded in business logic

## Repo structure

Domain-first layout — each service under `app/services/<domain>/`
owns its own `models.py`, `schemas.py`, `service.py`, `router.py`,
`dependencies.py`, and `jobs.py` where it has background work:

```
app/
├── main.py                    # FastAPI app factory, router wiring, request-ID middleware
├── worker.py                  # RQ worker entrypoint (python -m app.worker)
├── core/
│   ├── config.py              # Settings — every tunable, nothing hardcoded elsewhere
│   ├── db.py                  # async engine/session factory
│   ├── redis.py / queue.py    # async Redis client / sync RQ queue
│   ├── storage.py             # boto3/MinIO wrapper, EXIF stripping, lifecycle policy
│   └── logging.py             # structlog setup
└── services/
    ├── chart_calc/            # Skyfield-based sidereal chart engine (Phase 1)
    ├── profile/                # signup/login, birth profiles, DPDP account deletion (Phase 2/6)
    ├── entitlement/            # wallet/day-pass/subscription reserve-confirm-refund engine (Phase 3)
    ├── payments/                # Razorpay checkout + webhook handler (Phase 3)
    ├── llm/                     # provider-swappable Anthropic/Ollama client abstraction (Phase 4)
    ├── reading_generation/      # personalized topic-based readings (Phase 4)
    ├── ocr_ingestion/            # kundali screenshot → structured birth data (Phase 5)
    ├── palm_analysis/            # MediaPipe pre-filter + palm feature extraction (Phase 5)
    └── teaser/                   # free, public, no-auth sign-based teaser content (Phase 7)

alembic/                       # DB migrations
scripts/
├── run_gates.sh                # local merge gate: migrations + full test suite
└── generate_reference_fixtures.py  # dev-only oracle script, see note below — never a runtime dep
tests/                          # one file per domain, mirrors app/services/
docker-compose.yml               # Postgres + Redis + MinIO for local dev
.env.example                     # every config field, copy to .env and fill in
```

## Prerequisites

- Python 3.11+ (developed on 3.14)
- Docker + Docker Compose (Postgres, Redis, MinIO)
- Git Bash or another POSIX shell if running `scripts/run_gates.sh` on Windows

## Setup

```bash
# 1. Create and activate a virtualenv
python -m venv .venv
.venv/Scripts/activate        # Windows
# source .venv/bin/activate   # macOS/Linux

# 2. Install dependencies
pip install -r requirements.txt

# 3. Copy the env template and fill in real values
cp .env.example .env
```

`.env.example` documents every config field and which `pydantic-settings`
class it maps to (`app/core/config.py`) — add a field there before
adding a new key to either file, never the reverse.

**Minimum to run locally**: none of the API keys are required just to
boot the app and run the test suite — everything gracefully degrades
(routes that need a missing key return a clear error, e.g. profile
creation without `GEOCODING_GOOGLE_MAPS_API_KEY` returns 422). To
exercise the LLM-backed features for real (OCR, palm analysis, reading
generation, teaser), set at least one of:

- `LLM_OLLAMA_API_KEY` (Ollama Cloud — the cost-driven default provider)
- `LLM_ANTHROPIC_API_KEY`

Other optional keys for full functionality: `GEOCODING_GOOGLE_MAPS_API_KEY`
(birth-place → lat/long), `PAYMENT_RAZORPAY_*` (checkout/webhooks).
`AUTH_JWT_SECRET_KEY` has an insecure dev-only default — **must** be
overridden with a real random secret before any real deployment
(`python -c "import secrets; print(secrets.token_urlsafe(64))"`).

```bash
# 4. Start Postgres/Redis/MinIO
docker compose up -d

# 5. Apply migrations
python -m alembic upgrade head

# 6. Run the API
uvicorn app.main:app --reload

# 7. (separate terminal) Run the background job worker
# — reading generation, OCR extraction, and palm analysis all run here,
#   off the request thread, not in the API process
python -m app.worker
```

The API is now live at `http://localhost:8000`. First requests that
touch the chart engine or palm pre-filter will lazily download and
cache `de421.bsp` (~17MB, Skyfield/JPL ephemeris) and
`hand_landmarker.task` (MediaPipe model) to gitignored local data
dirs — a one-time delay, not a manual setup step.

## API docs

FastAPI generates these automatically from the code — always in sync,
nothing to maintain separately:

- **Swagger UI** (interactive, try-it-out): `http://localhost:8000/docs`
- **ReDoc** (read-only reference): `http://localhost:8000/redoc`
- **Raw OpenAPI 3.x spec**: `http://localhost:8000/openapi.json` —
  import into Postman/Insomnia, or feed to a codegen tool

Endpoints are grouped by domain (Auth, Profiles, Account, Payments,
Reading Generation, OCR Ingestion, Palm Analysis, Teaser).

## Running tests

```bash
# Full suite (needs docker compose up -d running — tests hit real
# Postgres/Redis/MinIO, not mocks, per this project's own discipline)
pytest

# Or the full local merge gate (migrations + full suite, same checks
# a CI workflow would run):
./scripts/run_gates.sh
```

Tests run against an isolated test database/Redis index
(`CORE_TEST_DATABASE_URL`, `CORE_TEST_REDIS_URL` in `.env.example`) —
never your dev data. A couple of tests are `skipif`-gated on a real
`LLM_OLLAMA_API_KEY`/`LLM_ANTHROPIC_API_KEY` being set and are skipped
(not failed) without one.

## Key architectural notes

- **Config-driven**: every tunable (credit costs, cache TTLs, model
  names, temperatures, retention windows...) lives in `app/core/config.py`,
  sourced from env vars. Grep for a literal in business logic before
  assuming it needs one — it usually shouldn't be there.
- **Provider-swappable LLM abstraction** (`app/services/llm/`):
  extraction, narrative, and teaser generation are each independently
  switchable between Anthropic and Ollama via config alone — every
  call site depends on a `Protocol`, never a concrete client class.
- **Reserve → run → confirm/refund** (`app/services/entitlement/`):
  every paid action (reading, OCR scan, palm analysis) reserves
  entitlement before doing any expensive work and confirms or refunds
  it afterward, row-locked against double-spend under real concurrency.
- **DPDP compliance** (`app/services/profile/account_deletion.py`):
  `DELETE /account` anonymizes PII while preserving the financial
  ledger's row shells (never cascade-deletes), and hard-deletes
  uploaded images immediately.

### Note on Swiss Ephemeris (`pyswisseph`)

`pyswisseph` is AGPL-3.0 — its network-use clause would require
open-sourcing this entire backend the moment it ran inside a live API.
It is **never** a runtime dependency here and must never be added to
`requirements.txt` or imported by app code. The chart engine is instead
built from independently published astronomical formulas (Meeus's
*Astronomical Algorithms*, IAU precession models). `scripts/generate_reference_fixtures.py`
is a **dev-only, disposable-use** script that uses `pyswisseph` purely
to generate the reference numbers committed at `tests/fixtures/reference_charts.json`
— run it once, manually, in a throwaway venv with `pip install pyswisseph`,
never as part of this app's own environment. See `PROJECT.md` and that
script's docstring for the full reasoning.
