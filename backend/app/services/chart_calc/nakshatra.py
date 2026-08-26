"""Nakshatra (lunar mansion) and pada (quarter) from sidereal longitude.

27 nakshatras of 13°20' (13.3333...°) each span the 360° sidereal
zodiac; each nakshatra divides into 4 padas of 3°20' (3.3333...°).
Standard, uncontested Vedic astrology arithmetic — not sourced from any
ephemeris library.
"""

from enum import IntEnum

NAKSHATRA_WIDTH_DEGREES = 360.0 / 27.0
PADA_WIDTH_DEGREES = NAKSHATRA_WIDTH_DEGREES / 4.0

NAKSHATRA_NAMES = [
    "Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira", "Ardra",
    "Punarvasu", "Pushya", "Ashlesha", "Magha", "Purva Phalguni", "Uttara Phalguni",
    "Hasta", "Chitra", "Swati", "Vishakha", "Anuradha", "Jyeshtha",
    "Mula", "Purva Ashadha", "Uttara Ashadha", "Shravana", "Dhanishta", "Shatabhisha",
    "Purva Bhadrapada", "Uttara Bhadrapada", "Revati",
]


class NakshatraLord(IntEnum):
    """Nakshatra lord, indexed to match the 9-planet Vimshottari sequence
    (0=Ketu ... repeats every 9 nakshatras, per tradition)."""
    KETU = 0
    VENUS = 1
    SUN = 2
    MOON = 3
    MARS = 4
    RAHU = 5
    JUPITER = 6
    SATURN = 7
    MERCURY = 8


def nakshatra_index(sidereal_longitude_degrees: float) -> int:
    """0-indexed nakshatra number, 0 = Ashwini."""
    return int((sidereal_longitude_degrees % 360.0) // NAKSHATRA_WIDTH_DEGREES)


def nakshatra_name(sidereal_longitude_degrees: float) -> str:
    return NAKSHATRA_NAMES[nakshatra_index(sidereal_longitude_degrees)]


def nakshatra_lord(sidereal_longitude_degrees: float) -> NakshatraLord:
    return NakshatraLord(nakshatra_index(sidereal_longitude_degrees) % 9)


def pada(sidereal_longitude_degrees: float) -> int:
    """1-indexed pada (quarter) within the nakshatra."""
    position_in_nakshatra = (sidereal_longitude_degrees % 360.0) % NAKSHATRA_WIDTH_DEGREES
    return int(position_in_nakshatra // PADA_WIDTH_DEGREES) + 1


def fraction_elapsed_in_nakshatra(sidereal_longitude_degrees: float) -> float:
    """How far through the current nakshatra, as a fraction [0, 1) —
    the input to Vimshottari dasha balance proration."""
    position_in_nakshatra = (sidereal_longitude_degrees % 360.0) % NAKSHATRA_WIDTH_DEGREES
    return position_in_nakshatra / NAKSHATRA_WIDTH_DEGREES
