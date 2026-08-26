package com.example.antardrishti.data.repository

import android.content.Context
import android.net.Uri
import com.example.antardrishti.data.remote.AntarDrishtiApi
import com.example.antardrishti.data.remote.MultipartHelper
import com.example.antardrishti.data.remote.dto.OcrScanResponse
import kotlinx.coroutines.flow.Flow
import kotlinx.serialization.json.Json

class OcrRepository(
    private val context: Context,
    private val api: AntarDrishtiApi,
    json: Json,
) : RepositoryBase(json) {

    /** Upload a kundali screenshot (202 + id); then [poll] for extracted birth data. */
    suspend fun scan(imageUri: Uri): Result<OcrScanResponse> = safe {
        val part = MultipartHelper.imagePart(context, imageUri)
        api.ocrScan(part)
    }

    fun poll(ocrId: String): Flow<Result<OcrScanResponse>> =
        pollResults(fetch = { api.getOcrScan(ocrId) }, isTerminal = { it.status.isTerminal })
}