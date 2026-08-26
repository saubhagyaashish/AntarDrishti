"""Tropical geocentric apparent ecliptic longitudes for the 7 classical
grahas, plus the lunar nodes (Rahu/Ketu).

Skyfield's `framelib.ecliptic_frame` gives the true ecliptic of date
(IAU 2000A precession/nutation baked in) — sanity-checked against the
Sun's known position at the 2026 equinox/solstice (359.9° / 89.9°,
correct to observation-time offset). No hand-derived precession model
needed for the 7 classical bodies.

The lunar nodes have no physical body to observe — they're geometric
intersection points — so they use Jean Meeus, *Astronomical Algorithms*
(2nd ed.), ch. 47: mean longitude of the ascending node
Ω = 125.04452 − 1934.136261·T, T = Julian centuries from J2000.0 TT.
This is public-domain astronomical formula, independent of any
ephemeris-library source code.
"""

from enum import StrEnum

from skyfield import framelib
from skyfield.timelib import Time

from app.services.chart_calc.ephemeris import get_ephemeris


class Graha(StrEnum):
    SUN = "sun"
    MOON = "moon"
    MARS = "mars"
    MERCURY = "mercury"
    JUPITER = "jupiter"
    VENUS = "venus"
    SATURN = "saturn"


_SKYFIELD_TARGET = {
    Graha.SUN: "sun",
    Graha.MOON: "moon",
    Graha.MARS: "mars barycenter",
    Graha.MERCURY: "mercury barycenter",
    Graha.JUPITER: "jupiter barycenter",
    Graha.VENUS: "venus barycenter",
    Graha.SATURN: "saturn barycenter",
}


def tropical_longitude(body: Graha, t: Time) -> float:
    """Geocentric apparent ecliptic longitude, in degrees [0, 360)."""
    eph = get_ephemeris()
    earth = eph["earth"]
    target = eph[_SKYFIELD_TARGET[body]]
    apparent = earth.at(t).observe(target).apparent()
    _lat, lon, _dist = apparent.frame_latlon(framelib.ecliptic_frame)
    return lon.degrees % 360.0


def mean_node_longitude(t: Time) -> float:
    """Rahu (mean ascending lunar node) tropical longitude.

    Meeus ch. 47: Ω = 125.04452 − 1934.136261·T (degrees),
    T = Julian centuries of TT since J2000.0.
    """
    julian_centuries = (t.tt - 2451545.0) / 36525.0
    omega = 125.04452 - 1934.136261 * julian_centuries
    return omega % 360.0


def ketu_longitude(rahu_longitude: float) -> float:
    """Ketu (descending node) is always exactly opposite Rahu."""
    return (rahu_longitude + 180.0) % 360.0
