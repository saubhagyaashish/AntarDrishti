"""MediaPipe Hand Landmarker wrapper — the free pre-filter that runs
before any paid vision-LLM call (PROJECT.md §4.4): validates a palm is
actually in frame and reasonably lit before spending money on
extraction. Uses the current Tasks API (`HandLandmarker`), not the
legacy `Hands` solution.

Model download follows the same pattern as Phase 1's Skyfield ephemeris
loader (`chart_calc/ephemeris.py`): fetched once on first use, cached to
disk, gitignored — not hand-committed.
"""

import io
import time
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import httpx
import mediapipe as mp
import numpy as np
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision
from PIL import Image

from app.core.config import Settings, get_settings
from app.core.logging import get_logger

_MODEL_URL = "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
_MODEL_FILENAME = "hand_landmarker.task"
_log = get_logger(__name__)

# Logged at import so the value in effect for this worker is visible on
# startup/reload (settings are read once and lru_cached, so this confirms
# whether .env changes were actually picked up).
_log.info("palm_prefilter_config", enable_hand_prefilter=get_settings().palm.enable_hand_prefilter)


def _ensure_model_downloaded(settings: Settings) -> Path:
    data_dir = Path(settings.palm.hand_landmarker_model_path)
    data_dir.mkdir(parents=True, exist_ok=True)
    model_path = data_dir / _MODEL_FILENAME
    if not model_path.exists():
        response = httpx.get(_MODEL_URL, timeout=60.0, follow_redirects=True)
        response.raise_for_status()
        model_path.write_bytes(response.content)
    return model_path


@lru_cache
def _landmarker() -> vision.HandLandmarker:
    settings = get_settings()
    model_path = _ensure_model_downloaded(settings)
    base_options = mp_python.BaseOptions(model_asset_path=str(model_path))
    options = vision.HandLandmarkerOptions(
        base_options=base_options,
        running_mode=vision.RunningMode.IMAGE,
        min_hand_detection_confidence=settings.palm.min_hand_detection_confidence,
    )
    return vision.HandLandmarker.create_from_options(options)


@dataclass
class PalmValidationResult:
    is_valid: bool
    reason: str | None = None


def _mean_brightness(image_bytes: bytes) -> float:
    grayscale = Image.open(io.BytesIO(image_bytes)).convert("L")
    return float(np.array(grayscale).mean())


def validate_palm_in_frame(image_bytes: bytes) -> PalmValidationResult:
    """Synchronous, free, local — runs before entitlement is touched.
    Its whole purpose is cheap rejection before any paid vision-LLM
    call fires, so queuing it would defeat the point."""
    settings = get_settings()
    start = time.perf_counter()

    brightness = _mean_brightness(image_bytes)
    if brightness < settings.palm.min_brightness_threshold:
        _log.info(
            "palm_prefilter_rejected", reason="too_dark", brightness=round(brightness, 1),
            duration_ms=round((time.perf_counter() - start) * 1000, 2),
        )
        return PalmValidationResult(is_valid=False, reason="Image is too dark — retake in better lighting.")

    # TEMPORARY: skip the MediaPipe hand pre-filter when disabled. MediaPipe's
    # HandLandmarker FATAL-aborts the whole process on some macOS builds and
    # the abort can't be caught — so we must not call it at all when it's off.
    # The brightness check above still runs; accept the image otherwise.
    if not settings.palm.enable_hand_prefilter:
        _log.info("palm_prefilter_skipped", reason="hand_prefilter_disabled", brightness=round(brightness, 1))
        return PalmValidationResult(is_valid=True)

    rgb_image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=np.array(rgb_image))

    result = _landmarker().detect(mp_image)
    duration_ms = round((time.perf_counter() - start) * 1000, 2)

    if not result.hand_landmarks:
        _log.info("palm_prefilter_rejected", reason="no_hand_detected", duration_ms=duration_ms)
        return PalmValidationResult(
            is_valid=False, reason="No hand detected in the image — make sure your palm is clearly visible."
        )

    # PROJECT.md §7's "OCR confidence" observability goal extends to
    # palm analysis — MediaPipe already computes this per detected hand,
    # just wasn't being logged.
    confidence = max(category.score for handedness in result.handedness for category in handedness)
    _log.info("palm_prefilter_accepted", confidence=round(confidence, 3), duration_ms=duration_ms)

    return PalmValidationResult(is_valid=True)
