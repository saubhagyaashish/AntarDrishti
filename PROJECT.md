# AntarDrishti — Backend Architecture

> **Product name: AntarDrishti (अंतर्दृष्टि)** — "inner vision / insight."
> Status: **pending manual verification** — no collision found in search as of
> this writing, but this must still be confirmed directly on Play Store, App
> Store, and via a trademark search on ipindiaonline.gov.in (Class 42 for
> software, Class 45 for astrology/spiritual services) before any branding,
> domain purchase, or app store listing is finalized.

## 1. What this document is

A single reference for how the backend is structured: services, data model,
tech choices, functional/non-functional requirements, and the
monetization/entitlement model. Written to onboard a new engineer or to
re-anchor decisions as the project grows.

---

## 2. Guiding principles

These are the decisions everything else follows from:

1. **Deterministic math and generative narrative are separate stages.**
   Chart calculation (planetary positions, houses, dasha) is pure math —
   compute it with an ephemeris library, never ask an LLM to infer it.
   The LLM's only job is turning verified structured data into readable
   text.
2. **The client is never trusted for anything that costs money.**
   Entitlement (subscription/credits) is checked and reserved
   server-side, at the exact call site of the expensive pipeline — not
   in the app UI.
3. **Free tier must be cheap to serve.** Free/teaser content should not
   invoke the personalized vision+LLM pipeline. Only paying users (or
   users who've earned a reward-ad unlock) trigger per-user AI calls.
4. **Everything deterministic is cached forever.** Same birth data →
   same chart, always. Compute once, reuse for every reading and
   follow-up chat message on that profile.
5. **Route by task, not by default.** Cheap/structured tasks (OCR
   parsing, image validation) use a cheap model; narrative generation
   uses a stronger model. Don't run everything on the most expensive
   tier by default.
6. **Payment truth lives in webhooks, not client callbacks.** Wallet and
   subscription state only change in response to verified,
   signature-checked, idempotent payment provider events.

---

## 3. System architecture

```
                        ┌───────────────┐
                        │  Client App   │
                        └───────┬───────┘
                                │
                        ┌───────▼────────┐
                        │ API Gateway/BFF │  (FastAPI)
                        └───────┬────────┘
                                │
        ┌───────────────┬──────┴──────┬────────────────┐
        │                │             │                │
┌───────▼──────┐ ┌───────▼──────┐ ┌────▼─────────┐ ┌────▼───────────┐
│ Profile Svc   │ │ Entitlement  │ │ Chart Calc   │ │ Payment Webhook │
│ (auth,        │ │ Svc          │ │ Svc          │ │ Handler         │
│ birth profiles│ │ (paywall     │ │ (pyswisseph, │ │ (Razorpay/      │
│ per user)     │ │ gate)        │ │ deterministic│ │ Stripe events)  │
└───────────────┘ └──────┬───────┘ │ stateless)   │ └─────────────────┘
                          │         └──────┬───────┘
                          │                │ (cached result)
                   ┌──────▼────────────────▼──────┐
                   │      Async Job Queue          │
                   │      (Redis / SQS)            │
                   └──────┬────────────────┬───────┘
                          │                │
                ┌─────────▼──────┐ ┌───────▼─────────┐
                │ OCR/Ingestion   │ │ Palm Analysis   │
                │ Svc             │ │ Svc             │
                │ (vision LLM,    │ │ (MediaPipe hand │
                │ kundali         │ │ validation +    │
                │ screenshot →    │ │ vision LLM      │
                │ structured data)│ │ feature extract)│
                └─────────┬───────┘ └───────┬─────────┘
                          │                 │
                   ┌──────▼─────────────────▼──────┐
                   │  Reading Generation Svc         │
                   │  (LLM orchestration; routes     │
                   │  Haiku for extraction, Sonnet    │
                   │  for narrative; grounded in      │
                   │  chart JSON, low temperature      │
                   │  on factual claims)              │
                   └──────────────┬────────────────┘
                                  │
                   ┌──────────────▼────────────────┐
                   │  Postgres │ Redis │ Object Store│
                   │  (structured data, cache,       │
                   │  uploaded images)                │
                   └──────────────────────────────────┘
```

---

## 4. Services

### 4.1 Profile Service
- Auth (signup/login), session management
- Multiple birth profiles per account (self + family members)
- Manual birth-detail entry (date, time, place → geocoded lat/long +
  timezone) as the primary input path; screenshot upload as an
  alternative that routes through OCR/Ingestion for confirmation before
  saving

### 4.2 Chart Calculation Service
- Built on **Skyfield** (MIT license, NASA JPL DE ephemeris data) rather
  than `pyswisseph`. `pyswisseph`/Swiss Ephemeris is AGPL-3.0; AGPL's
  network-use clause means any web API calling it must either
  open-source the whole calling service or buy Astrodienst's
  Professional License (~CHF 750 one-time, ~₹70k+). Skyfield avoids that
  exposure entirely — no license to buy, no code to open-source.
  **Do not reintroduce `pyswisseph` as a runtime dependency without
  re-litigating this.**
- The Vedic-specific layer (ayanamsha conversion, nakshatra, dasha,
  house systems) is built in-house on top of Skyfield, by studying (not
  importing) reference implementations — see below.
- Pure function: `(date, time, lat, long, ayanamsha) → chart JSON`
  (planets, houses, nakshatra, dasha periods, key yogas)
- Stateless, deterministic, cheap to compute (pure CPU math, no API
  cost) — cache the output keyed on input hash, forever
- Reference implementations to study (never import as a runtime
  dependency — small/hobby-maintained, and some are license-incompatible):
  - **Kerykeion** — AGPL-3.0. Read-only reference. Must never be
    imported into this codebase under any circumstance.
  - **jyotishganit** (MIT, built on Skyfield) — closest match to what
    we need (nakshatra, Vimshottari dasha, panchanga, divisional
    charts). Very young (0.1.3, ~23 commits) — study its algorithms,
    reimplement, don't hard-depend.
  - **diliprk/VedicAstro** (MIT) — good reference for dasha/KP
    significator logic, but depends on `flatlib`'s sidereal branch,
    which itself wraps `pyswisseph` — study only, never import.
- Because we're re-deriving Vedic math ourselves instead of inheriting
  Swiss Ephemeris's decades-hardened implementation, the reference-chart
  accuracy test suite (§7) is a hard correctness gate for this service,
  not a nice-to-have.

### 4.3 OCR/Ingestion Service
- Parses uploaded kundali screenshots (arbitrary source apps, arbitrary
  layouts) into structured birth data using a vision LLM rather than
  classical OCR+regex, since screenshot formats vary too much for
  regex to generalize
- Always surfaces extracted fields back to the user for confirmation
  before they're used — never trust OCR blindly for something this
  sensitive to small errors
- Gated behind entitlement (day pass or subscription), same as the
  reading pipeline — it's a vision-LLM call, so it must not be
  reachable from the free tier

### 4.4 Palm Analysis Service
- **MVP approach:** MediaPipe Hands (free, production-grade) validates
  a palm is actually in frame and reasonably lit → cheap rejection
  before spending on a vision LLM call → vision LLM (Claude/GPT-4V
  class) describes palm features in a structured format
- **Later:** swap in a trained line-segmentation model (reference:
  `yeonsumia/palmistry`, `Palm-Astro-Application`) once real usage data
  justifies the investment
- Explicitly out of scope for MVP: training custom CV models

### 4.5 Reading Generation Service
- Orchestrator: chart JSON + palm features JSON + topic (career /
  marriage / health / general) → grounded prompt → LLM → narrative
- **Model routing:** cheap/structured sub-tasks (validation,
  extraction) → Haiku-class model; narrative generation → Sonnet-class
  model; low temperature for anything stating a fact from the chart
  JSON, more creative latitude only in the wrapping narrative language
- Prompt-cache the chart JSON across a profile's readings and follow-up
  chat turns

### 4.6 Entitlement Service *(built — see `/entitlement_backend`)*
- `check_and_reserve()` / `confirm_success()` / `refund_on_failure()`
  implementing reserve → run → confirm/refund
- Row-level locking (`SELECT ... FOR UPDATE`) on the wallet to prevent
  concurrent double-spend
- Three entitlement paths: active subscription, day pass (time-boxed,
  soft-capped), or credit balance (rewarded-unlock, Phase 2)

### 4.7 Payment Webhook Handler *(built)*
- Signature-verified, idempotent processing of subscription and
  payment-captured events
- The only writer of `Subscription.status` and `Wallet.credit_balance`

### 4.8 Async Job Queue
- Image processing and LLM calls run off the request thread
- Client polls or receives a websocket/push update on completion

---

## 5. Data model (summary)

| Entity | Purpose |
|---|---|
| `User` | Account identity |
| `Subscription` | Plan status, provider subscription id, period end |
| `Wallet` | Current credit balance (non-negative, enforced by DB constraint) |
| `CreditTransaction` | Immutable ledger — purchase / reserve / consume / refund, never mutated |
| `ReadingRequest` | One row per attempted reading, tracks its own lifecycle for safe refunds |
| *(profile-specific, not yet built)* `BirthProfile` | Saved birth details per person |
| *(not yet built)* `ChartCache` | Cached chart JSON keyed on birth-data hash |
| *(not yet built)* `ProcessedWebhookEvent` | Dedup table for webhook idempotency |
| *(not yet built)* `DayPass` | Time-boxed entitlement record (start/expiry, action count) — powers the ₹49/24h tier |

Full field-level definitions live in `models.py`.

---

## 6. Functional requirements

| Area | Requirement | Phase |
|---|---|---|
| Onboarding | Signup/login, multiple profiles per account | MVP |
| Kundali input | Manual entry with place autocomplete → lat/long/tz | MVP |
| Kundali input | Screenshot upload → OCR → user confirms | MVP |
| Chart | Planetary positions, houses, nakshatra, dasha, key yogas | MVP |
| Chart | Visual chart rendering (North/South Indian style) | MVP |
| Palm | Upload with in-app capture guidance | MVP |
| Palm | Frame/quality validation before running paid pipeline | MVP |
| Reading | Topic-based readings (career/marriage/health/general) | MVP |
| Reading | Downloadable PDF report | Phase 2 |
| Reading | Follow-up chat grounded in own chart | Phase 2 |
| Engagement | Kundali matching (compatibility between two profiles) | Phase 2 |
| Engagement | Daily/monthly horoscope push notifications | Phase 2 |
| Monetization | Free teaser (sign-based, no personalized pipeline) | MVP |
| Monetization | Day pass (₹49 / 24h, capped personalized actions) | MVP |
| Monetization | Subscription (unlimited, ad-free) | MVP |
| Monetization | Rewarded-video unlock for one personalized reading | Phase 2 |

---

## 7. Non-functional requirements

- **Performance:** chart calc sub-second; reading generation streamed
  to the client rather than blocking on full completion
- **Scalability:** chart results and prompt context cached aggressively;
  LLM cost is the main variable cost, so tiering and caching directly
  protect margin
- **Security:** encryption at rest/in transit; birth data and palm
  photos treated as sensitive — palm images in particular handled with
  biometric-data-level caution (minimal retention, EXIF/location
  stripped, explicit consent, clear deletion flow)
- **Compliance:** India's DPDP Act baseline (consent capture,
  deletion-on-request) from day one, not retrofitted later
- **Accuracy:** chart engine reference-tested against known published
  horoscopes before launch; LLM factual claims grounded strictly in
  chart JSON
- **Content safety:** no medical/financial/legal-advice-shaped output;
  disclaimers on health/marriage/finance topics; image upload validated
  as an actual hand/document, not an arbitrary photo vector
- **Observability:** per-stage logging (OCR confidence, chart calc time,
  LLM latency and cost) so bottlenecks and cost spikes are visible per
  pipeline stage, not just in aggregate
- **Localization:** language is a prompt parameter from day one
  (Hindi + English minimum for an India-first launch)

---

## 8. Monetization & entitlement model

| Tier | Content | Cost to serve | Revenue |
|---|---|---|---|
| Free teaser | Generic sign-based content, pre-generated or cheap-model, ads shown | ~₹0 | Ad impressions |
| Rewarded unlock | One personalized reading after a rewarded video | ~₹2–4 | Ad revenue funds the reading directly |
| Day pass | Unlimited personalized readings + chat for 24h, soft-capped at N actions/day | ~₹2–4 × capped actions (worst case ~₹30–60) | ₹49 / 24h |
| Subscription | Unlimited personalized readings, chat, no ads, kundali matching | ~₹2–4 per reading actually used | ₹149–299/month |

Day pass replaces the one-time-purchase tier: at ₹49 for unlimited-for-a-day
vs. ₹49–99 for a single reading, the old one-time unlock stops being a
rational choice once a day pass exists, so it's dropped rather than run
alongside it.

Enforcement: see `/entitlement_backend`. Free tier is architecturally
incapable of triggering the paid pipeline — it's not a UI restriction,
the route simply doesn't depend on the entitlement-gated pipeline call.
Screenshot upload (OCR/Ingestion) is also gated behind entitlement, not
free — it's a vision-LLM call, so it must not be reachable pre-payment
any more than the reading pipeline is. A soft per-day action cap
(proposed: 15–20 personalized actions) applies to both the day pass and
subscription tiers so "unlimited" has a real ceiling and can't be turned
into a net-negative day by a single heavy user.

Avoid fear-based teaser copy ("something big is coming — unlock to find
out"). Sell the paywall on depth/personalization, not manufactured
anxiety — better long-term retention and fewer complaints.

---

## 9. Cost economics (reference numbers)

Per full personalized reading (2 images + chart JSON in, multi-topic
narrative out), at Sonnet-class pricing: **≈ $0.025–0.03 (~₹2–3)**.
Per follow-up chat message with cached chart context: **≈ $0.002–0.005**.
Chart calculation itself: effectively free (local CPU math).

These are current as of this document's writing — LLM API pricing
changes over time; re-check before finalizing unit economics for
external use (investor deck, pricing page).

---

## 10. Tech stack

| Layer | Choice | Why |
|---|---|---|
| API framework | FastAPI (Python) | Async-friendly, matches the ephemeris/ML ecosystem being Python-native |
| Astro engine | `Skyfield` (MIT) + in-house Vedic math layer | NASA JPL DE ephemeris data, MIT license — avoids `pyswisseph`'s AGPL network-use exposure (would otherwise require open-sourcing the backend or an Astrodienst Professional License) |
| ORM | SQLAlchemy | Row-level locking support (`with_for_update`) needed for the wallet |
| Primary DB | PostgreSQL | Structured data, transactional integrity for the ledger |
| Cache/queue | Redis | Chart-result caching, rate limiting, job queue |
| Object storage | S3-compatible | Uploaded palm photos / kundali screenshots |
| Vision/text LLM | Claude API (model-routed: Haiku for extraction, Sonnet for narrative) | Cost/quality tiering |
| Hand landmarks | MediaPipe Hands | Free, production-grade, pre-filters bad palm uploads before paid LLM calls |
| Payments | Razorpay (India-first) | Native UPI support, standard for Indian consumer apps |

---

## 11. Proposed repo structure

```
backend/
├── app/
│   ├── main.py                 # FastAPI app entrypoint
│   ├── database.py             # session factory
│   ├── auth.py                 # auth dependency
│   ├── models.py                # SQLAlchemy models
│   ├── entitlement.py           # paywall gate logic
│   ├── deps.py                  # FastAPI dependencies
│   ├── routes/
│   │   ├── reading.py
│   │   ├── profile.py
│   │   └── webhooks.py
│   ├── services/
│   │   ├── chart_calc.py        # Skyfield-based wrapper
│   │   ├── ocr_ingestion.py
│   │   ├── palm_analysis.py
│   │   └── reading_generation.py
│   └── pipeline.py              # orchestrates the above per reading request
├── tests/
│   └── test_chart_calc.py       # reference-chart accuracy tests
├── alembic/                     # DB migrations
└── requirements.txt
```

---

## 12. Phased roadmap

**MVP**
- Manual birth entry, chart calc, single-topic reading, palm upload,
  free teaser, one-time purchase unlock, subscription

**Phase 2**
- Kundali screenshot OCR, follow-up chat, kundali matching, daily
  horoscope notifications, rewarded-video unlock

**Phase 3**
- Custom-trained palm line segmentation model, B2B/API licensing,
  multi-language expansion beyond Hindi/English

---

## 13. Open decisions / not yet built

- `BirthProfile`, `ChartCache`, `ProcessedWebhookEvent` models
- Actual `chart_calc.py` implementation (Skyfield-based wrapper)
- Rate limiting policy per tier (esp. "unlimited" subscription chat and
  the day pass — both need a concrete soft cap, proposed 15–20
  personalized actions/day, to prevent abuse)
- Ayanamsha default and whether it's user-configurable in MVP
- Data retention window for uploaded palm photos before deletion