"""Typed wrapper around Google's Geocoding API (birth-place text -> lat/
long) plus an offline IANA timezone lookup. Every external dependency
gets a thin wrapper like this one, so swapping providers later only
touches this file, never the call sites.
"""

import httpx
from pydantic import BaseModel
from timezonefinder import TimezoneFinder

from app.core.config import Settings

_GEOCODE_URL = "https://maps.googleapis.com/maps/api/geocode/json"

# TimezoneFinder holds an in-memory spatial index — expensive to build,
# safe and fast to reuse across requests.
_timezone_finder = TimezoneFinder(in_memory=True)


class GeocodeResult(BaseModel):
    latitude: float
    longitude: float
    formatted_address: str


class GeocodingError(Exception):
    pass


async def geocode_place(place_text: str, settings: Settings) -> GeocodeResult:
    if not settings.geocoding.google_maps_api_key:
        raise GeocodingError("GEOCODING_GOOGLE_MAPS_API_KEY is not configured")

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


def lookup_timezone(latitude: float, longitude: float) -> str:
    """IANA timezone name (e.g. 'Asia/Kolkata'), fully offline."""
    timezone_name = _timezone_finder.timezone_at(lat=latitude, lng=longitude)
    if timezone_name is None:
        raise GeocodingError(f"No timezone found for coordinates ({latitude}, {longitude})")
    return timezone_name
