package com.example.antardrishti.data.repository

import com.example.antardrishti.data.remote.AntarDrishtiApi
import com.example.antardrishti.data.remote.dto.BirthProfileCreateRequest
import com.example.antardrishti.data.remote.dto.BirthProfileResponse
import com.example.antardrishti.data.remote.dto.ChartResult
import kotlinx.serialization.json.Json

class ProfilesRepository(
    private val api: AntarDrishtiApi,
    json: Json,
) : RepositoryBase(json) {

    private val _profilesFlow = kotlinx.coroutines.flow.MutableStateFlow<List<BirthProfileResponse>?>(null)
    val profilesFlow: kotlinx.coroutines.flow.StateFlow<List<BirthProfileResponse>?> = _profilesFlow

    suspend fun create(
        label: String,
        birthDate: String,
        birthTime: String,
        birthPlace: String,
    ): Result<BirthProfileResponse> = safe {
        val created = api.createProfile(BirthProfileCreateRequest(label, birthDate, birthTime, birthPlace))
        val current = _profilesFlow.value.orEmpty()
        _profilesFlow.value = current + created
        created
    }

    suspend fun list(): Result<List<BirthProfileResponse>> = safe {
        val list = api.listProfiles()
        _profilesFlow.value = list
        list
    }

    suspend fun refresh(): Result<List<BirthProfileResponse>> = list()

    suspend fun chart(profileId: String): Result<ChartResult> = safe { api.getChart(profileId) }
}