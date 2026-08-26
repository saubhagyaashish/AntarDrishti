"""Dev-only reference-fixture generator — NOT part of the application.

Run this manually, once, in a throwaway local venv with `pyswisseph`
installed:

    python -m venv scripts/.oracle-venv
    scripts/.oracle-venv/Scripts/pip install pyswisseph
    scripts/.oracle-venv/Scripts/python scripts/generate_reference_fixtures.py

`pyswisseph` is AGPL-3.0 (see PROJECT.md §4.2 and the Phase 1 plan for
why it's not a runtime dependency of this app). This script exists
*solely* to print reference numbers into a JSON file for test
assertions — it is never imported by application code, never added to
`requirements.txt`, and `scripts/.oracle-venv/` is gitignored. The
*output* (`tests/fixtures/reference_charts.json`) is just data — planet
longitudes, an ayanamsha value, an ascendant, a nakshatra index — and is
committed.

Ayanamsha note: `swe.get_ayanamsa_ut()` under SIDM_TRUE_CITRA has a
reported (closed-as-invalid, but unverified-fixed) bug returning 0.0
(https://github.com/astrorigin/pyswisseph/issues/40). This script never
calls that function. Instead, ayanamsha is derived implicitly as
(tropical_longitude − sidereal_longitude) of the same body, computed
independently for all 7 planets — which must all agree with each other
if the sidereal calculation is behaving correctly, giving this script an
internal cross-check before its output is even trusted as a fixture.

Phase 6 addition: also emits a `mean_lahiri_ayanamsha_value` per case
(SIDM_LAHIRI, same implicit-derivation + cross-check technique) — used
to calibrate `chart_calc/ayanamsha.py`'s mean-Lahiri reference-epoch
constant, since published literature values for it disagree by ~1
arcsec depending on historical convention (see that module's docstring).
"""

import json
from pathlib import Path

import swisseph as swe

PLANETS = {
    "sun": swe.SUN,
    "moon": swe.MOON,
    "mars": swe.MARS,
    "mercury": swe.MERCURY,
    "jupiter": swe.JUPITER,
    "venus": swe.VENUS,
    "saturn": swe.SATURN,
}

# (label, year, month, day, hour_utc, minute_utc, latitude, longitude)
TEST_CASES = [
    ("new_delhi_1990", 1990, 5, 15, 10, 30, 28.6139, 77.2090),
    ("mumbai_1985", 1985, 8, 20, 4, 15, 19.0760, 72.8777),
    ("london_1975", 1975, 12, 1, 18, 0, 51.5074, -0.1278),
    ("sydney_2005", 2005, 3, 10, 2, 45, -33.8688, 151.2093),
    ("new_york_1960", 1960, 7, 4, 14, 20, 40.7128, -74.0060),
    ("cairo_1920", 1920, 1, 1, 6, 0, 30.0444, 31.2357),
    ("tokyo_2050", 2050, 11, 11, 9, 9, 35.6762, 139.6503),
    ("chennai_1945", 1945, 8, 15, 12, 0, 13.0827, 80.2707),
    ("reykjavik_2000", 2000, 2, 29, 23, 59, 64.1466, -21.9426),
    ("cape_town_1999", 1999, 9, 9, 9, 9, -33.9249, 18.4241),
]

NAKSHATRA_NAMES = [
    "Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira", "Ardra",
    "Punarvasu", "Pushya", "Ashlesha", "Magha", "Purva Phalguni", "Uttara Phalguni",
    "Hasta", "Chitra", "Swati", "Vishakha", "Anuradha", "Jyeshtha",
    "Mula", "Purva Ashadha", "Uttara Ashadha", "Shravana", "Dhanishta", "Shatabhisha",
    "Purva Bhadrapada", "Uttara Bhadrapada", "Revati",
]


def nakshatra_of(sidereal_longitude: float) -> tuple[str, float]:
    width = 360.0 / 27.0
    index = int((sidereal_longitude % 360.0) // width)
    fraction_elapsed = ((sidereal_longitude % 360.0) % width) / width
    return NAKSHATRA_NAMES[index], fraction_elapsed


def compute_ayanamsha_value(jd_ut: float, sid_mode: int) -> float:
    """Implicit derivation + cross-check across all 7 planets — see
    module docstring for why this avoids the buggy get_ayanamsa_ut()."""
    swe.set_sid_mode(sid_mode, 0, 0)

    estimates = []
    for code in PLANETS.values():
        tropical, _ = swe.calc_ut(jd_ut, code, 0)
        sidereal, _ = swe.calc_ut(jd_ut, code, swe.FLG_SIDEREAL)
        estimates.append((tropical[0] - sidereal[0]) % 360.0)

    spread = max(estimates) - min(estimates)
    if spread > 0.01:
        raise RuntimeError(
            f"Ayanamsha estimates disagree by {spread:.6f}° across planets (sid_mode={sid_mode}) — "
            "oracle output looks unreliable, do not trust this fixture."
        )
    return sum(estimates) / len(estimates)


def compute_case(year, month, day, hour, minute, lat, lon) -> dict:
    jd_ut = swe.julday(year, month, day, hour + minute / 60.0)

    ayanamsha_value = compute_ayanamsha_value(jd_ut, swe.SIDM_TRUE_CITRA)
    mean_lahiri_ayanamsha_value = compute_ayanamsha_value(jd_ut, swe.SIDM_LAHIRI)

    swe.set_sid_mode(swe.SIDM_TRUE_CITRA, 0, 0)
    planet_data = {}
    for name, code in PLANETS.items():
        tropical, _ = swe.calc_ut(jd_ut, code, 0)
        sidereal, _ = swe.calc_ut(jd_ut, code, swe.FLG_SIDEREAL)
        planet_data[name] = {"tropical_longitude": tropical[0], "sidereal_longitude": sidereal[0]}

    whole_sign = b"W"
    _cusps, ascmc = swe.houses_ex(jd_ut, lat, lon, whole_sign, swe.FLG_SIDEREAL)
    ascendant_sidereal = ascmc[0]

    moon_nakshatra, moon_fraction_elapsed = nakshatra_of(planet_data["moon"]["sidereal_longitude"])

    return {
        "julian_day_ut": jd_ut,
        "ayanamsha_value": ayanamsha_value,
        "mean_lahiri_ayanamsha_value": mean_lahiri_ayanamsha_value,
        "ascendant_sidereal_longitude": ascendant_sidereal,
        "planets": planet_data,
        "moon_nakshatra": moon_nakshatra,
        "moon_fraction_elapsed_in_nakshatra": moon_fraction_elapsed,
    }


def main() -> None:
    fixtures = {}
    for label, year, month, day, hour, minute, lat, lon in TEST_CASES:
        fixtures[label] = {
            "input": {
                "year": year, "month": month, "day": day,
                "hour_utc": hour, "minute_utc": minute,
                "latitude": lat, "longitude": lon,
            },
            "expected": compute_case(year, month, day, hour, minute, lat, lon),
        }

    output_path = Path(__file__).parent.parent / "tests" / "fixtures" / "reference_charts.json"
    output_path.write_text(json.dumps(fixtures, indent=2))
    print(f"Wrote {len(fixtures)} reference charts to {output_path}")


if __name__ == "__main__":
    main()
