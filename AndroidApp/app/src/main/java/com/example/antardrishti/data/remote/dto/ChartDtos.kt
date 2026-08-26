package com.example.antardrishti.data.remote.dto

import kotlinx.serialization.Serializable

/**
 * Nakshatra lord index (Vimshottari): 0=Ketu, 1=Venus, 2=Sun, 3=Moon,
 * 4=Mars, 5=Rahu, 6=Jupiter, 7=Saturn, 8=Mercury. The API sends an integer.
 */
object NakshatraLord {
    val NAMES = listOf("Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu", "Jupiter", "Saturn", "Mercury")
    fun nameOf(index: Int): String = NAMES.getOrElse(index) { "—" }
}

@Serializable
data class PlanetPosition(
    val body: String,
    val tropical_longitude: Double,
    val sidereal_longitude: Double,
    val sign: Int,                 // 0-11
    val house: Int,                // 1-12
    val nakshatra: String,
    val nakshatra_pada: Int,       // 1-4
)

@Serializable
data class AscendantInfo(
    val tropical_longitude: Double,
    val sidereal_longitude: Double,
    val sign: Int,                 // 0-11
)

@Serializable
data class Antardasha(
    val lord: Int,                 // NakshatraLord index
    val start: String,
    val end: String,
)

@Serializable
data class Mahadasha(
    val lord: Int,                 // NakshatraLord index
    val start: String,
    val end: String,
    val antardashas: List<Antardasha>,
)

@Serializable
data class ChartResult(
    val birth_datetime_utc: String,
    val latitude: Double,
    val longitude: Double,
    val ayanamsha_method: String,
    val house_system: String,
    val ayanamsha_value: Double,
    val ascendant: AscendantInfo,
    val planets: List<PlanetPosition>,
    val dasha: List<Mahadasha>,
    val yogas: List<String>,
)