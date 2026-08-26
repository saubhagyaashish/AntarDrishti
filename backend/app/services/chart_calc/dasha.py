"""Vimshottari Dasha: the 120-year planetary period cycle used for
timing predictions in Vedic astrology.

Standard, uncontested algorithm (not sourced from any ephemeris
library):
1. The birth Mahadasha lord is the lord of the Moon's nakshatra at birth.
2. The *balance* of that first Mahadasha is prorated by how far the Moon
   has already progressed through that nakshatra:
   balance_years = (1 − fraction_elapsed) × that_lord's_full_period.
3. Subsequent Mahadasha periods follow the fixed 9-planet sequence
   (Ketu→Venus→Sun→Moon→Mars→Rahu→Jupiter→Saturn→Mercury) with fixed
   lengths (7/20/6/10/7/18/16/19/17 years), cycling indefinitely.
4. Each Mahadasha subdivides into Antardashas (sub-periods) for all 9
   planets in the same sequence starting from the Mahadasha's own lord,
   each proportional to (antardasha_lord's_years / 120) × mahadasha_years.

Deeper nesting (Pratyantardasha) is out of scope for Phase 1 — not
needed for MVP readings.
"""

from datetime import datetime, timedelta

from pydantic import BaseModel

from app.services.chart_calc.nakshatra import NakshatraLord, fraction_elapsed_in_nakshatra, nakshatra_lord

DASHA_SEQUENCE: list[NakshatraLord] = [
    NakshatraLord.KETU,
    NakshatraLord.VENUS,
    NakshatraLord.SUN,
    NakshatraLord.MOON,
    NakshatraLord.MARS,
    NakshatraLord.RAHU,
    NakshatraLord.JUPITER,
    NakshatraLord.SATURN,
    NakshatraLord.MERCURY,
]

DASHA_YEARS: dict[NakshatraLord, int] = {
    NakshatraLord.KETU: 7,
    NakshatraLord.VENUS: 20,
    NakshatraLord.SUN: 6,
    NakshatraLord.MOON: 10,
    NakshatraLord.MARS: 7,
    NakshatraLord.RAHU: 18,
    NakshatraLord.JUPITER: 16,
    NakshatraLord.SATURN: 19,
    NakshatraLord.MERCURY: 17,
}

TOTAL_CYCLE_YEARS = sum(DASHA_YEARS.values())  # 120
_DAYS_PER_YEAR = 365.25  # tropical-year approximation, standard for dasha arithmetic


class Antardasha(BaseModel):
    lord: NakshatraLord
    start: datetime
    end: datetime


class Mahadasha(BaseModel):
    lord: NakshatraLord
    start: datetime
    end: datetime
    antardashas: list[Antardasha]


def _antardashas_for(mahadasha_lord: NakshatraLord, start: datetime, mahadasha_years: float) -> list[Antardasha]:
    lord_start_index = DASHA_SEQUENCE.index(mahadasha_lord)
    sequence_from_lord = DASHA_SEQUENCE[lord_start_index:] + DASHA_SEQUENCE[:lord_start_index]

    antardashas = []
    cursor = start
    for antardasha_lord in sequence_from_lord:
        antardasha_years = mahadasha_years * DASHA_YEARS[antardasha_lord] / TOTAL_CYCLE_YEARS
        antardasha_end = cursor + timedelta(days=antardasha_years * _DAYS_PER_YEAR)
        antardashas.append(Antardasha(lord=antardasha_lord, start=cursor, end=antardasha_end))
        cursor = antardasha_end
    return antardashas


def compute_vimshottari_dasha(
    birth_datetime: datetime,
    moon_sidereal_longitude_degrees: float,
    lifespan_years: int = 120,
) -> list[Mahadasha]:
    """Mahadasha periods (with one level of Antardasha nesting) from
    birth through `lifespan_years` (default: one full 120-year cycle).
    """
    birth_lord = nakshatra_lord(moon_sidereal_longitude_degrees)
    fraction_elapsed = fraction_elapsed_in_nakshatra(moon_sidereal_longitude_degrees)

    birth_lord_index = DASHA_SEQUENCE.index(birth_lord)
    sequence_from_birth = DASHA_SEQUENCE[birth_lord_index:] + DASHA_SEQUENCE[:birth_lord_index]

    mahadashas: list[Mahadasha] = []
    cursor = birth_datetime
    total_years_covered = 0.0
    is_first = True

    for lord in sequence_from_birth:
        full_years = DASHA_YEARS[lord]
        years = full_years * (1 - fraction_elapsed) if is_first else full_years
        is_first = False

        end = cursor + timedelta(days=years * _DAYS_PER_YEAR)
        mahadashas.append(
            Mahadasha(
                lord=lord,
                start=cursor,
                end=end,
                antardashas=_antardashas_for(lord, cursor, years),
            )
        )
        cursor = end
        total_years_covered += years
        if total_years_covered >= lifespan_years:
            break

    return mahadashas
