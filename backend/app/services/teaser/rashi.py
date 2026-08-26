"""Sidereal Rashi (sign) names for the 12 int values the chart engine
already uses. Source of truth for the int↔sign mapping is
`chart_calc/houses.py:sign_index` — `int(sidereal_longitude // 30) %
12`, i.e. index 0 = 0-30 deg sidereal longitude = Mesha. Defined here
(not in `chart_calc`) because naming signs for display/prompts is a
presentation concern of whichever domain first needs it — `chart_calc`
itself only ever operates on the raw int.
"""

RASHI_NAMES: dict[int, str] = {
    0: "Mesha (Aries)",
    1: "Vrishabha (Taurus)",
    2: "Mithuna (Gemini)",
    3: "Karka (Cancer)",
    4: "Simha (Leo)",
    5: "Kanya (Virgo)",
    6: "Tula (Libra)",
    7: "Vrishchika (Scorpio)",
    8: "Dhanu (Sagittarius)",
    9: "Makara (Capricorn)",
    10: "Kumbha (Aquarius)",
    11: "Meena (Pisces)",
}
