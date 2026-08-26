"""Ascendant (Lagna) and whole-sign house assignment.

Ascendant formula: Jean Meeus, *Astronomical Algorithms* (2nd ed.), the
standard spherical-trigonometry rising-point formula —

    tan(λ_asc) = −cos(RAMC) / (sin(ε)·tan(φ) + cos(ε)·sin(RAMC))

where RAMC is the Right Ascension of the Midheaven (= local apparent
sidereal time expressed as an angle), ε is the true obliquity of the
ecliptic, and φ is the site's geographic latitude.

RAMC comes from Skyfield's own apparent sidereal time (`Time.gast`).
Obliquity comes from Skyfield's own `nutationlib.mean_obliquity` (IAU
2003/Capitaine model — the same one Skyfield uses internally for its
own frame transforms) plus the nutation-in-obliquity term from
`nutationlib.iau2000a` — both already-computed, self-consistent values
rather than a separately hand-derived polynomial.

Whole-sign houses only need the Ascendant's *sign*, not an exact cusp
degree: house N is simply the sign N−1 positions after the Ascendant's
sign.
"""

import math

from skyfield.nutationlib import iau2000a, mean_obliquity
from skyfield.timelib import Time

from app.services.chart_calc.ayanamsha import to_sidereal


def _true_obliquity_degrees(t: Time) -> float:
    mean_obliquity_arcsec = mean_obliquity(t.tdb)
    _delta_psi, delta_epsilon = iau2000a(t.tt)
    # iau2000a returns tenths of a micro-arcsecond; convert to arcsec.
    delta_epsilon_arcsec = delta_epsilon / 1e7
    return (mean_obliquity_arcsec + delta_epsilon_arcsec) / 3600.0


def ramc_degrees(t: Time, longitude_east_degrees: float) -> float:
    local_sidereal_hours = (t.gast + longitude_east_degrees / 15.0) % 24.0
    return local_sidereal_hours * 15.0


def tropical_ascendant(t: Time, latitude_degrees: float, longitude_east_degrees: float) -> float:
    ramc = math.radians(ramc_degrees(t, longitude_east_degrees))
    epsilon = math.radians(_true_obliquity_degrees(t))
    phi = math.radians(latitude_degrees)

    y = -math.cos(ramc)
    x = math.sin(epsilon) * math.tan(phi) + math.cos(epsilon) * math.sin(ramc)
    # tan(θ) = tan(θ+180°): the equation alone can't distinguish the
    # Ascendant from the Descendant, and atan2(y, x) resolves to the
    # latter. +180° selects the correct (rising, eastern-horizon) root —
    # confirmed against the reference-chart suite across both
    # hemispheres, not curve-fit to a single case.
    return (math.degrees(math.atan2(y, x)) + 180.0) % 360.0


def sidereal_ascendant(t: Time, latitude_degrees: float, longitude_east_degrees: float, ayanamsha_method: str) -> float:
    return to_sidereal(tropical_ascendant(t, latitude_degrees, longitude_east_degrees), t, ayanamsha_method)


def sign_index(sidereal_longitude_degrees: float) -> int:
    """0 = Aries, 1 = Taurus, ... 11 = Pisces."""
    return int(sidereal_longitude_degrees // 30.0) % 12


def whole_sign_house(body_sidereal_longitude_degrees: float, ascendant_sidereal_longitude_degrees: float) -> int:
    """1-indexed house number under the whole-sign system."""
    return ((sign_index(body_sidereal_longitude_degrees) - sign_index(ascendant_sidereal_longitude_degrees)) % 12) + 1
