package com.example.antardrishti.data.repository

import com.example.antardrishti.data.remote.AntarDrishtiApi
import com.example.antardrishti.data.remote.dto.ReadingResponse
import com.example.antardrishti.data.remote.dto.ReadingTopic
import kotlinx.coroutines.flow.Flow
import kotlinx.serialization.json.Json

class ReadingsRepository(
    private val api: AntarDrishtiApi,
    json: Json,
) : RepositoryBase(json) {

    /** Request a reading (202 + id); then [poll] for the generated text. */
    suspend fun create(profileId: String, topic: ReadingTopic): Result<ReadingResponse> = safe {
        api.createReading(com.example.antardrishti.data.remote.dto.ReadingCreateRequest(profileId, topic))
    }

    fun poll(readingId: String): Flow<Result<ReadingResponse>> =
        pollResults(fetch = { api.getReading(readingId) }, isTerminal = { it.status.isTerminal })
}