"""MVP yoga detectors — a deliberately small subset (3 of hundreds of
traditional yogas). Each detector is an independent, isolated pure
function; adding more later never touches the existing ones.

Takes plain `{body_name: sign_index}` dicts rather than the Pydantic
`PlanetPosition` model, so this module has no dependency on
`chart_calc.models` — `engine.py` composes the two.
"""

# 0=Aries ... 11=Pisces, standard Vedic rulerships.
SIGN_LORDS = [
    "mars", "venus", "mercury", "moon", "sun", "mercury",
    "venus", "mars", "jupiter", "saturn", "saturn", "jupiter",
]

KENDRA_OFFSETS = (0, 3, 6, 9)  # houses 1, 4, 7, 10 from a reference sign
TRIKONA_OFFSETS = (0, 4, 8)  # houses 1, 5, 9 from a reference sign


def _house_distance(from_sign: int, to_sign: int) -> int:
    """1-indexed house distance, counting inclusively (as Vedic
    astrology does: same sign = 1st house from itself)."""
    return ((to_sign - from_sign) % 12) + 1


def has_gajakesari_yoga(moon_sign: int, jupiter_sign: int) -> bool:
    """Jupiter in a kendra (1st/4th/7th/10th) from the Moon."""
    return _house_distance(moon_sign, jupiter_sign) in (1, 4, 7, 10)


def has_raj_yoga(kendra_lord_sign: int, trikona_lord_sign: int) -> bool:
    """Simplified check: lord of a kendra (1/4/7/10) and lord of a
    trikona (1/5/9) occupying the same sign (conjunction). A full
    aspect-based check is deferred beyond MVP."""
    return kendra_lord_sign == trikona_lord_sign


def has_kemadruma_yoga(moon_sign: int, occupied_signs: set[int]) -> bool:
    """Moon isolated: no planets in the 2nd or 12th sign from the Moon.
    `occupied_signs` should exclude the Moon's own placement."""
    second_sign = (moon_sign + 1) % 12
    twelfth_sign = (moon_sign - 1) % 12
    return second_sign not in occupied_signs and twelfth_sign not in occupied_signs


def evaluate_yogas(body_signs: dict[str, int], ascendant_sign: int) -> list[str]:
    """Run every MVP yoga detector against a computed chart, return the
    names of the ones that are active.

    `body_signs` must contain all 7 classical grahas (Rahu/Ketu are
    irrelevant here — they traditionally rule no sign, so they never
    appear as a kendra/trikona lord).
    """
    active: list[str] = []

    if has_gajakesari_yoga(body_signs["moon"], body_signs["jupiter"]):
        active.append("Gajakesari Yoga")

    moon_sign = body_signs["moon"]
    occupied_excl_moon = {sign for body, sign in body_signs.items() if body != "moon"}
    if has_kemadruma_yoga(moon_sign, occupied_excl_moon):
        active.append("Kemadruma Yoga")

    kendra_lord_signs = {body_signs[SIGN_LORDS[(ascendant_sign + offset) % 12]] for offset in KENDRA_OFFSETS}
    trikona_lord_signs = {body_signs[SIGN_LORDS[(ascendant_sign + offset) % 12]] for offset in TRIKONA_OFFSETS}
    if any(has_raj_yoga(k, tr) for k in kendra_lord_signs for tr in trikona_lord_signs):
        active.append("Raj Yoga")

    return active
