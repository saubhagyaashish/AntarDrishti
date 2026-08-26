"""Typed wrapper around Google's Geocoding API (birth-place text -> lat/
long) plus an offline IANA timezone lookup. Every external dependency
gets a thin wrapper like this one, so swapping providers later only
touches this file, never the call sites.
"""

import logging

import httpx
from pydantic import BaseModel
from timezonefinder import TimezoneFinder

from app.core.config import Settings

_GEOCODE_URL = "https://maps.googleapis.com/maps/api/geocode/json"

# TimezoneFinder holds an in-memory spatial index — expensive to build,
# safe and fast to reuse across requests.
_timezone_finder = TimezoneFinder(in_memory=True)

logger = logging.getLogger(__name__)


class GeocodeResult(BaseModel):
    latitude: float
    longitude: float
    formatted_address: str


class GeocodingError(Exception):
    pass


# ── TEMPORARY DEV FALLBACK — remove me ──────────────────────────────────────
# The configured Google API key currently returns REQUEST_DENIED/permission
# denied (Geocoding API not enabled for it). In development we swallow that
# error and substitute a placeholder birth location so profile creation
# still works locally. Production is unaffected — it keeps the real error.
# TODO: remove once GEOCODING_GOOGLE_MAPS_API_KEY has the Geocoding API enabled.
_DEV_FALLBACK = GeocodeResult(
    latitude=28.6139,   # New Delhi
    longitude=77.2090,
    formatted_address="Dev fallback location (geocoding disabled)",
)


async def geocode_place(place_text: str, settings: Settings) -> GeocodeResult:
    if not settings.geocoding.google_maps_api_key:
        if settings.core.environment == "development":
            logger.warning(
                "Geocoding key missing — using dev fallback for %r", place_text
            )
            return _DEV_FALLBACK
        raise GeocodingError("GEOCODING_GOOGLE_MAPS_API_KEY is not configured")

    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                _GEOCODE_URL,
                params={"address": place_text, "key": settings.geocoding.google_maps_api_key},
                timeout=10.0,
            )
            response.raise_for_status()
            data = response.json()

        if data["status"] != "OK":
            raise GeocodingError(f"Geocoding failed for {place_text!r}: {data['status']}")

        result = data["results"][0]
        location = result["geometry"]["location"]
        return GeocodeResult(
            latitude=location["lat"],
            longitude=location["lng"],
            formatted_address=result["formatted_address"],
        )
    except Exception as exc:
        if settings.core.environment == "development":
            logger.warning(
                "Geocoding failed (%s) — using dev fallback for %r", exc, place_text
            )
            return _DEV_FALLBACK
        raise GeocodingError(f"Geocoding failed for {place_text!r}: {exc}") from exc


def lookup_timezone(latitude: float, longitude: float) -> str:
    """IANA timezone name (e.g. 'Asia/Kolkata'), fully offline."""
    timezone_name = _timezone_finder.timezone_at(lat=latitude, lng=longitude)
    if timezone_name is None:
        raise GeocodingError(f"No timezone found for coordinates ({latitude}, {longitude})")
    return timezone_name
