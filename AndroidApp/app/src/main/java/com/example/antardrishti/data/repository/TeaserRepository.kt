package com.example.antardrishti.data.repository

import com.example.antardrishti.data.remote.AntarDrishtiApi
import com.example.antardrishti.data.remote.dto.ReadingTopic
import com.example.antardrishti.data.remote.dto.TeaserResponse
import kotlinx.serialization.json.Json

class TeaserRepository(
    private val api: AntarDrishtiApi,
    json: Json,
) : RepositoryBase(json) {

    /** Free, no-auth daily teaser for a sidereal Rashi sign (0-11). */
    suspend fun get(sign: Int, topic: ReadingTopic): Result<TeaserResponse> = safe {
        api.getTeaser(sign, topic.key)
    }
}