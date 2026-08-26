package com.example.antardrishti.ui.util

/** Sidereal Rashi (sign) names, index 0-11 as used by the API (0=Mesha … 11=Meena). */
val RASHI_NAMES = listOf(
    "Mesha (Aries)",
    "Vrishabha (Taurus)",
    "Mithuna (Gemini)",
    "Karka (Cancer)",
    "Simha (Leo)",
    "Kanya (Virgo)",
    "Tula (Libra)",
    "Vrishchika (Scorpio)",
    "Dhanu (Sagittarius)",
    "Makara (Capricorn)",
    "Kumbha (Aquarius)",
    "Meena (Pisces)",
)

/** Short glyph per Rashi index, for the chart wheel. */
val RASHI_GLYPHS = listOf("♈", "♉", "♊", "♋", "♌", "♍", "♎", "♏", "♐", "♑", "♒", "♓")

/** Planet body key → short label + glyph, matching `ChartResult.planets[].body`. */
object Planets {
    private val map = linkedMapOf(
        "sun" to ("Su" to "☉"),
        "moon" to ("Mo" to "☽"),
        "mars" to ("Ma" to "♂"),
        "mercury" to ("Me" to "☿"),
        "jupiter" to ("Ju" to "♃"),
        "venus" to ("Ve" to "♀"),
        "saturn" to ("Sa" to "♄"),
        "rahu" to ("Ra" to "☊"),
        "ketu" to ("Ke" to "☋"),
    )
    fun label(body: String): String = map[body]?.first ?: body.take(2).replaceFirstChar { it.uppercase() }
    fun glyph(body: String): String = map[body]?.second ?: "•"
}