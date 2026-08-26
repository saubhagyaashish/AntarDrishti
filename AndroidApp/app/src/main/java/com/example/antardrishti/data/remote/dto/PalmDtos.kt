package com.example.antardrishti.data.remote.dto

import kotlinx.serialization.Serializable

/** Descriptive fields per major palm line — what's visible, not diagnostic claims. */
@Serializable
data class PalmFeatures(
    val heart_line: String? = null,
    val head_line: String? = null,
    val life_line: String? = null,
    val fate_line: String? = null,
    val overall_impression: String? = null,
    val bhavishyavani: String? = null,
)

@Serializable
data class PalmReadingResponse(
    val id: String,
    val status: ActionStatus,
    val extracted_features: PalmFeatures? = null,
    val created_at: String,
)