"""The pure function contract from PROJECT.md §4.2:
(birth_datetime, lat, long, ayanamsha, house_system) -> chart JSON.

Stateless, deterministic, no I/O beyond the module-level ephemeris
singleton (ephemeris.py) — everything needed is composed from the other
chart_calc modules, each independently unit-testable.
"""

from datetime import datetime, timezone

from app.core.config import get_settings
from app.services.chart_calc.ayanamsha import compute_ayanamsha, to_sidereal
from app.services.chart_calc.dasha import compute_vimshottari_dasha
from app.services.chart_calc.ephemeris import get_timescale
from app.services.chart_calc.houses import sidereal_ascendant, sign_index, tropical_ascendant, whole_sign_house
from app.services.chart_calc.nakshatra import nakshatra_name, pada
from app.services.chart_calc.planets import Graha, ketu_longitude, mean_node_longitude, tropical_longitude
from app.services.chart_calc.schemas import AscendantInfo, ChartResult, PlanetPosition
from app.services.chart_calc.yogas import evaluate_yogas

_SUPPORTED_AYANAMSHA_METHODS = {"true_chitra_paksha", "mean_lahiri"}
_SUPPORTED_HOUSE_SYSTEMS = {"whole_sign"}


def compute_chart(
    birth_datetime_utc: datetime,
    latitude: float,
    longitude: float,
    ayanamsha_method: str | None = None,
    house_system: str | None = None,
) -> ChartResult:
    settings = get_settings()
    ayanamsha_method = ayanamsha_method or settings.chart.ayanamsha_method
    house_system = house_system or settings.chart.house_system

    if ayanamsha_method not in _SUPPORTED_AYANAMSHA_METHODS:
        raise ValueError(f"Unsupported ayanamsha method: {ayanamsha_method}")
    if house_system not in _SUPPORTED_HOUSE_SYSTEMS:
        raise ValueError(f"Unsupported house system: {house_system}")

    if birth_datetime_utc.tzinfo is None:
        birth_datetime_utc = birth_datetime_utc.replace(tzinfo=timezone.utc)

    ts = get_timescale()
    t = ts.from_datetime(birth_datetime_utc)

    ayanamsha_value = compute_ayanamsha(t, ayanamsha_method)
    asc_tropical = tropical_ascendant(t, latitude, longitude)
    asc_sidereal = sidereal_ascendant(t, latitude, longitude, ayanamsha_method)
    asc_sign = sign_index(asc_sidereal)

    planets: list[PlanetPosition] = []
    for graha in Graha:
        trop = tropical_longitude(graha, t)
        planets.append(_build_planet_position(graha.value, trop, t, asc_sidereal, ayanamsha_method))

    rahu_trop = mean_node_longitude(t)
    ketu_trop = ketu_longitude(rahu_trop)
    planets.append(_build_planet_position("rahu", rahu_trop, t, asc_sidereal, ayanamsha_method))
    planets.append(_build_planet_position("ketu", ketu_trop, t, asc_sidereal, ayanamsha_method))

    moon_sidereal = next(p.sidereal_longitude for p in planets if p.body == "moon")
    dasha = compute_vimshottari_dasha(birth_datetime_utc, moon_sidereal)

    body_signs = {p.body: p.sign for p in planets}
    yogas = evaluate_yogas(body_signs, asc_sign)

    return ChartResult(
        birth_datetime_utc=birth_datetime_utc,
        latitude=latitude,
        longitude=longitude,
        ayanamsha_method=ayanamsha_method,
        house_system=house_system,
        ayanamsha_value=ayanamsha_value,
        ascendant=AscendantInfo(
            tropical_longitude=asc_tropical,
            sidereal_longitude=asc_sidereal,
            sign=asc_sign,
        ),
        planets=planets,
        dasha=dasha,
        yogas=yogas,
    )


def _build_planet_position(
    name: str, tropical: float, t, ascendant_sidereal: float, ayanamsha_method: str
) -> PlanetPosition:
    sidereal = to_sidereal(tropical, t, ayanamsha_method)
    sign = sign_index(sidereal)
    house = whole_sign_house(sidereal, ascendant_sidereal)
    return PlanetPosition(
        body=name,
        tropical_longitude=tropical,
        sidereal_longitude=sidereal,
        sign=sign,
        house=house,
        nakshatra=nakshatra_name(sidereal),
        nakshatra_pada=pada(sidereal),
    )
