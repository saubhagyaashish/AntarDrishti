package com.example.antardrishti.data.remote.dto

import kotlinx.serialization.Serializable

@Serializable
data class BirthProfileCreateRequest(
    val label: String,
    val birth_date: String,        // ISO date, e.g. "1990-05-21"
    val birth_time: String,        // 24h time, e.g. "14:30"
    val birth_place_text: String,
)

@Serializable
data class ChartSummary(
    val ascendant_sign: Int,       // 0-11 (sidereal Rashi)
    val moon_sign: Int,            // 0-11
)

@Serializable
data class BirthProfileResponse(
    val id: String,
    val label: String,
    val birth_date: String,
    val birth_time: String,
    val birth_place_text: String,
    val latitude: Double,
    val longitude: Double,
    val timezone: String,
    val created_at: String,
    val chart_summary: ChartSummary? = null,
)