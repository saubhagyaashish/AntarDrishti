package com.example.antardrishti.data.remote.dto

import kotlinx.serialization.Serializable

@Serializable
data class TeaserResponse(
    val sign: Int,          // 0-11 sidereal Rashi
    val sign_name: String,  // e.g. "Mesha (Aries)"
    val topic: ReadingTopic,
    val content: String,
)