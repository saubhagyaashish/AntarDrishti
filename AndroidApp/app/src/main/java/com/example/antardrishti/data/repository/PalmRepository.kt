package com.example.antardrishti.data.repository

import android.content.Context
import android.net.Uri
import com.example.antardrishti.data.remote.AntarDrishtiApi
import com.example.antardrishti.data.remote.MultipartHelper
import com.example.antardrishti.data.remote.dto.PalmReadingResponse
import kotlinx.coroutines.flow.Flow
import kotlinx.serialization.json.Json

class PalmRepository(
    private val context: Context,
    private val api: AntarDrishtiApi,
    json: Json,
) : RepositoryBase(json) {

    /** Upload a palm photo for a profile (202 + id); then [poll] for the features. */
    suspend fun upload(profileId: String, imageUri: Uri): Result<PalmReadingResponse> = safe {
        val part = MultipartHelper.imagePart(context, imageUri)
        api.uploadPalm(profileId, part)
    }

    fun poll(palmId: String): Flow<Result<PalmReadingResponse>> =
        pollResults(fetch = { api.getPalmReading(palmId) }, isTerminal = { it.status.isTerminal })
}