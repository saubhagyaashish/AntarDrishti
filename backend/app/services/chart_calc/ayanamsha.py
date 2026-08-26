"""Two ayanamsha (tropical-to-sidereal offset) implementations, selected
via `ChartConfig.ayanamsha_method` ("true_chitra_paksha" or
"mean_lahiri").

--- True Chitra Paksha (star-tracking) ---

ayanamsha(t) = tropical_ecliptic_longitude_of_Spica(t) − 180°, fixing
the star Chitra (Spica, α Virginis) at exactly 180° sidereal longitude
(0° Libra). Spica's catalog position (Hipparcos HIP 65474, J2000.0) is
run through the same apparent-position pipeline Skyfield uses for
planets, so this is self-consistent with `planets.tropical_longitude` —
both inherit the same IAU 2000A precession/nutation model, with no
separately hand-derived precession polynomial to get subtly wrong.

Spica catalog values: RA 201.29824701°, Dec −11.16132203°, proper motion
μ_α* = −42.35 mas/yr, μ_δ = −30.67 mas/yr, parallax 12.44 mas
(Hipparcos, via SIMBAD/Wikidata for HIP 65474).

--- Mean Lahiri (Lieske 1976 accumulated-precession polynomial) ---

mean_lahiri_ayanamsha(t) = reference_value + AP(t)/3600, where AP is the
Lieske (1976) / IAU 1976 accumulated general precession in longitude,
AP(T) = 5028.796195·T + 2.2108696·T² arcsec (T = Julian centuries of TT
from J2000.0) — an independently published astronomical constant, same
sourcing standard as Phase 1's Meeus formulas, not derived from any
ephemeris library's source.

The reference epoch value itself is genuinely ambiguous in the
literature (sources disagree by ~1 arcsec depending on whether they use
the old Besselian-1900 convention or the modern Julian-centuries-from-
J2000 convention). Rather than picking one on faith, it was calibrated
against `scripts/generate_reference_fixtures.py`'s SIDM_LAHIRI oracle
output (dev-only pyswisseph, never a runtime dependency) across all 10
reference test cases spanning 1920–2050: the implied reference value
was consistent to within ~30 arcsec across that entire 130-year span,
averaging to 23.856650°. That's the value used below.
"""

from functools import lru_cache

from skyfield import framelib
from skyfield.starlib import Star
from skyfield.timelib import Time

from app.services.chart_calc.ephemeris import get_ephemeris

_SPICA_RA_DEGREES = 201.29824701
_SPICA_DEC_DEGREES = -11.16132203
_SPICA_PM_RA_MAS_PER_YEAR = -42.35
_SPICA_PM_DEC_MAS_PER_YEAR = -30.67
_SPICA_PARALLAX_MAS = 12.44

# Calibrated against the pyswisseph SIDM_LAHIRI oracle — see module
# docstring. Spread across the 10-case, 1920-2050 fixture set: ~30 arcsec.
_MEAN_LAHIRI_REFERENCE_AYANAMSHA_DEGREES = 23.856650


@lru_cache
def _spica() -> Star:
    return Star(
        ra_hours=_SPICA_RA_DEGREES / 15.0,
        dec_degrees=_SPICA_DEC_DEGREES,
        ra_mas_per_year=_SPICA_PM_RA_MAS_PER_YEAR,
        dec_mas_per_year=_SPICA_PM_DEC_MAS_PER_YEAR,
        parallax_mas=_SPICA_PARALLAX_MAS,
    )


def true_chitra_paksha_ayanamsha(t: Time) -> float:
    """True Chitra Paksha ayanamsha in degrees, at time t."""
    eph = get_ephemeris()
    earth = eph["earth"]
    apparent = earth.at(t).observe(_spica()).apparent()
    _lat, lon, _dist = apparent.frame_latlon(framelib.ecliptic_frame)
    return (lon.degrees - 180.0) % 360.0


def _accumulated_precession_arcsec(julian_centuries_from_j2000: float) -> float:
    """Lieske (1976) / IAU 1976 accumulated general precession in
    longitude — see module docstring."""
    T = julian_centuries_from_j2000
    return 5028.796195 * T + 2.2108696 * T**2


def mean_lahiri_ayanamsha(t: Time) -> float:
    """Mean-polynomial Lahiri ayanamsha in degrees, at time t."""
    julian_centuries = (t.tt - 2451545.0) / 36525.0
    accumulated_precession_degrees = _accumulated_precession_arcsec(julian_centuries) / 3600.0
    return (_MEAN_LAHIRI_REFERENCE_AYANAMSHA_DEGREES + accumulated_precession_degrees) % 360.0


_AYANAMSHA_FUNCTIONS = {
    "true_chitra_paksha": true_chitra_paksha_ayanamsha,
    "mean_lahiri": mean_lahiri_ayanamsha,
}


def compute_ayanamsha(t: Time, method: str) -> float:
    try:
        fn = _AYANAMSHA_FUNCTIONS[method]
    except KeyError:
        raise ValueError(f"Unknown ayanamsha method: {method!r}") from None
    return fn(t)


def to_sidereal(tropical_longitude_degrees: float, t: Time, method: str) -> float:
    return (tropical_longitude_degrees - compute_ayanamsha(t, method)) % 360.0
