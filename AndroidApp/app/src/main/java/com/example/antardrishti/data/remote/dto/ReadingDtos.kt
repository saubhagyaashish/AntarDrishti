package com.example.antardrishti.data.remote.dto

import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable

@Serializable
enum class ReadingTopic(val key: String) {
    @SerialName("career") CAREER("career"),
    @SerialName("marriage") MARRIAGE("marriage"),
    @SerialName("health") HEALTH("health"),
    @SerialName("general") GENERAL("general");
}

@Serializable
enum class ActionStatus {
    @SerialName("reserved") RESERVED,
    @SerialName("completed") COMPLETED,
    @SerialName("failed") FAILED,
    @SerialName("refunded") REFUNDED;

    /** Background-work status: anything still `reserved` means keep polling. */
    val isTerminal: Boolean get() = this != RESERVED
}

@Serializable
data class ReadingCreateRequest(
    val birth_profile_id: String,
    val topic: ReadingTopic,
)

@Serializable
data class ReadingResponse(
    val id: String,
    val topic: ReadingTopic,
    val status: ActionStatus,
    val generated_text: String? = null,
    val created_at: String,
)