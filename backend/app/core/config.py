"""Central configuration surface. Every tunable value lives here, sourced
from environment variables / .env — never hardcode a tunable in business
logic. Add a field here before adding a literal anywhere else.
"""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class CoreSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="CORE_", env_file=".env", extra="ignore")

    environment: str = "development"
    database_url: str = "postgresql+asyncpg://antardrishti:antardrishti@localhost:5432/antardrishti"
    test_database_url: str = "postgresql+asyncpg://antardrishti:antardrishti@localhost:5432/antardrishti_test"
    redis_url: str = "redis://localhost:6380/0"
    test_redis_url: str = "redis://localhost:6380/1"
    s3_endpoint_url: str = "http://localhost:9000"
    s3_access_key: str = "minioadmin"
    s3_secret_key: str = "minioadmin"
    s3_bucket: str = "antardrishti-uploads"
    # Kundali screenshots and palm photos both expire automatically after
    # this many days via the bucket's own lifecycle policy — PROJECT.md's
    # "clear deletion flow" for biometric-adjacent data, enforced by S3
    # itself rather than an application-level cleanup job.
    image_retention_days: int = 14
    # Only relevant to browser-based clients (Expo web, a future admin
    # panel) — CORS is a browser-only mechanism, so the React Native app
    # on a device/emulator is never affected by this. Comma-separated in
    # the env var; defaults cover Expo's own dev server ports.
    cors_allow_origins: str = "http://localhost:19006,http://localhost:8081,http://localhost:19000"

    @property
    def cors_allow_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_allow_origins.split(",") if origin.strip()]


class ChartConfig(BaseSettings):
    """Phase 1 — Chart Calculation Service."""

    model_config = SettingsConfigDict(env_prefix="CHART_", env_file=".env", extra="ignore")

    ephemeris_kernel: str = "de421.bsp"
    ephemeris_data_dir: str = "app/services/chart_calc/data"
    # "true_chitra_paksha" (star-tracking, default) or "mean_lahiri"
    # (Lieske 1976 accumulated-precession polynomial) — see
    # chart_calc/ayanamsha.py.
    ayanamsha_method: str = "true_chitra_paksha"
    node_type: str = "mean"
    house_system: str = "whole_sign"
    cache_forever: bool = True


class AuthConfig(BaseSettings):
    """Phase 2 — Profile & Auth."""

    model_config = SettingsConfigDict(env_prefix="AUTH_", env_file=".env", extra="ignore")

    # Dev-only default — every real deployment MUST override this via env.
    jwt_secret_key: str = "dev-only-insecure-secret-override-in-production"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 30


class GeocodingConfig(BaseSettings):
    """Phase 2 — Profile & Auth (birth-place -> lat/long)."""

    model_config = SettingsConfigDict(env_prefix="GEOCODING_", env_file=".env", extra="ignore")

    google_maps_api_key: str = ""


class EntitlementConfig(BaseSettings):
    """Phase 3 — Entitlement & Payments."""

    model_config = SettingsConfigDict(env_prefix="ENTITLEMENT_", env_file=".env", extra="ignore")

    max_actions_per_period: int = 18
    day_pass_duration_hours: int = 24
    reading_credit_cost: int = 1
    # OCR/Palm get their own separate caps and costs, not shared with
    # reading generation — vision-extraction calls are much cheaper than
    # a full narrative reading, and each is roughly a one-time-per-
    # profile action rather than something repeated many times a day.
    ocr_credit_cost: int = 1
    palm_analysis_credit_cost: int = 1
    max_ocr_actions_per_period: int = 10
    max_palm_actions_per_period: int = 10


class PaymentConfig(BaseSettings):
    """Phase 3 — Entitlement & Payments."""

    model_config = SettingsConfigDict(env_prefix="PAYMENT_", env_file=".env", extra="ignore")

    day_pass_price_inr: int = 49
    subscription_monthly_price_inr: int = 199
    # Credits are a secondary top-up path (gifts/promos/future rewarded-ad
    # crediting) — deliberately not the primary tier, so this is priced
    # to not undercut the day pass for anyone using more than ~4 credits.
    credit_pack_size: int = 5
    credit_pack_price_inr: int = 199
    razorpay_key_id: str = ""
    razorpay_key_secret: str = ""
    razorpay_webhook_secret: str = ""
    razorpay_subscription_plan_id: str = ""


class LLMConfig(BaseSettings):
    """Phase 4/5 — Reading Generation, OCR/Ingestion, Palm Analysis.

    Extraction (vision + structured JSON, e.g. OCR) and narrative
    (long-form text) are independently provider-switchable — flip
    `extraction_provider` / `narrative_provider` between "anthropic" and
    "ollama" without touching any call site, since every caller depends
    on the Protocol in `app/services/llm/protocols.py`, never a concrete
    client class.
    """

    model_config = SettingsConfigDict(env_prefix="LLM_", env_file=".env", extra="ignore")

    extraction_provider: str = "anthropic"
    narrative_provider: str = "anthropic"

    anthropic_api_key: str = ""
    anthropic_extraction_model: str = "claude-haiku-4-5"
    anthropic_narrative_model: str = "claude-sonnet-5"

    ollama_api_key: str = ""
    ollama_base_url: str = "https://ollama.com"
    # Ollama Cloud's actual catalog only exposes large-tier models (no
    # sub-10B sizes hosted) — confirmed via a live `client.list()` call.
    # gemma4:31b is the cheapest vision-capable model in that catalog;
    # qwen3.5 is cloud-hosted only at 397b, likely overkill (cost/
    # latency) for single-screenshot structured extraction.
    ollama_extraction_model: str = "gemma4:31b"
    # GLM-5.2: top open-weight model by Intelligence Index; GPT-OSS-120B
    # was considered and passed over for being comparatively weak at
    # creative-writing polish, which matters more for narrative than
    # for extraction. Confirmed working live (real streamed response).
    ollama_narrative_model: str = "glm-5.2"

    factual_temperature: float = 0.0
    narrative_temperature: float = 0.7

    # Phase 7 — Free Teaser Tier: independently configurable from
    # narrative_provider/model, since the teaser must stay on the
    # cheapest viable option regardless of what the paid narrative
    # pipeline uses. Defaults to Ollama (the cost-driven provider).
    teaser_provider: str = "ollama"
    anthropic_teaser_model: str = "claude-haiku-4-5"
    ollama_teaser_model: str = "glm-5.2"
    teaser_temperature: float = 0.7


class PalmAnalysisConfig(BaseSettings):
    """Phase 5 — Palm Analysis (MediaPipe pre-filter)."""

    model_config = SettingsConfigDict(env_prefix="PALM_", env_file=".env", extra="ignore")

    hand_landmarker_model_path: str = "app/services/palm_analysis/data"
    min_hand_detection_confidence: float = 0.5
    min_brightness_threshold: float = 40.0  # mean 0-255 grayscale brightness
    # TEMPORARY: MediaPipe's HandLandmarker FATAL-aborts the whole process on
    # some macOS builds (DrishtiMetalHelper "Service is unavailable"), and the
    # abort can't be caught from Python. Disable the hand pre-filter locally so
    # the API stays up — only the cheap brightness check runs. Flip to true
    # (or remove this gate) once MediaPipe works again on the host.
    enable_hand_prefilter: bool = True


class LoggingConfig(BaseSettings):
    """Phase 6 — Hardening."""

    model_config = SettingsConfigDict(env_prefix="LOGGING_", env_file=".env", extra="ignore")

    log_level: str = "INFO"
    # "console" (colored, human-readable) in dev, "json" in prod — keyed
    # off core.environment by default, but independently overridable.
    log_format: str = "console"


class TeaserConfig(BaseSettings):
    """Phase 7 — Free Teaser Tier."""

    model_config = SettingsConfigDict(env_prefix="TEASER_", env_file=".env", extra="ignore")

    # A 1-hour buffer past a calendar day — the Redis key itself is
    # already date-scoped (see teaser/cache.py), so this TTL only needs
    # to outlive that key until the UTC date rolls over and a fresh key
    # gets created anyway; it's a cleanup safety net, not the source of
    # per-day freshness.
    cache_ttl_hours: int = 25


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    core: CoreSettings = Field(default_factory=CoreSettings)
    chart: ChartConfig = Field(default_factory=ChartConfig)
    auth: AuthConfig = Field(default_factory=AuthConfig)
    geocoding: GeocodingConfig = Field(default_factory=GeocodingConfig)
    entitlement: EntitlementConfig = Field(default_factory=EntitlementConfig)
    payment: PaymentConfig = Field(default_factory=PaymentConfig)
    llm: LLMConfig = Field(default_factory=LLMConfig)
    palm: PalmAnalysisConfig = Field(default_factory=PalmAnalysisConfig)
    logging: LoggingConfig = Field(default_factory=LoggingConfig)
    teaser: TeaserConfig = Field(default_factory=TeaserConfig)


@lru_cache
def get_settings() -> Settings:
    return Settings()
