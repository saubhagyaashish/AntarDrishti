package com.example.antardrishti.data.remote.dto

import kotlinx.serialization.Serializable

/** Mirrors the backend `Error` schema: `{ "detail": "..." }`. */
@Serializable
data class ErrorDto(val detail: String = "")