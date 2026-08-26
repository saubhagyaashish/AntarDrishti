package com.example.antardrishti.data.remote.dto

import kotlinx.serialization.Serializable

/** Loose strings — the user confirms extracted values before use. */
@Serializable
data class OcrExtractionData(
    val name: String? = null,
    val birth_date: String? = null,
    val birth_time: String? = null,
    val birth_place: String? = null,
)

@Serializable
data class OcrScanResponse(
    val id: String,
    val status: ActionStatus,
    val extracted_data: OcrExtractionData? = null,
    val created_at: String,
)