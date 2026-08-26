package com.example.antardrishti.ui.feature.palmistry

import android.net.Uri
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.example.antardrishti.data.remote.dto.BirthProfileResponse
import com.example.antardrishti.data.remote.dto.PalmReadingResponse
import com.example.antardrishti.data.repository.PalmRepository
import com.example.antardrishti.data.repository.ProfilesRepository
import com.example.antardrishti.ui.UiState
import kotlinx.coroutines.launch

class PalmistryViewModel(
    private val palm: PalmRepository,
    private val profiles: ProfilesRepository,
) : ViewModel() {

    var selectedProfile by mutableStateOf<BirthProfileResponse?>(null)
        private set
    var profilesState by mutableStateOf<UiState<List<BirthProfileResponse>>>(UiState.Loading)
        private set
    var pickedUri by mutableStateOf<Uri?>(null)
        private set
    var state by mutableStateOf<UiState<PalmReadingResponse>>(
        UiState.Empty("Pick a palm photo to analyse the major lines."),
    )
        private set

    init {
        observeProfiles()
        loadProfiles()
    }

    private fun observeProfiles() {
        viewModelScope.launch {
            profiles.profilesFlow.collect { list ->
                if (list != null) {
                    if (list.isEmpty()) {
                        profilesState = UiState.Empty("Add a birth profile first to attach a palm reading.")
                        selectedProfile = null
                    } else {
                        profilesState = UiState.Success(list)
                        if (selectedProfile == null || list.none { it.id == selectedProfile?.id }) {
                            selectedProfile = list.first()
                        } else {
                            selectedProfile = list.firstOrNull { it.id == selectedProfile?.id } ?: list.first()
                        }
                    }
                }
            }
        }
    }

    fun loadProfiles() {
        viewModelScope.launch {
            if (profilesState !is UiState.Success) {
                profilesState = UiState.Loading
            }
            profiles.refresh().fold(
                onSuccess = { /* profilesFlow observer updates profilesState and selectedProfile */ },
                onFailure = {
                    if (profilesState !is UiState.Success) {
                        profilesState = UiState.Error(it.message ?: "Couldn't load profiles")
                    }
                },
            )
        }
    }

    fun selectProfile(p: BirthProfileResponse) { selectedProfile = p }

    fun analyse(uri: Uri) {
        val profile = selectedProfile
        if (profile == null) {
            state = UiState.Error("Pick a birth profile first", retryable = false)
            return
        }
        pickedUri = uri
        viewModelScope.launch {
            state = UiState.Working("Reading your palm…")
            palm.upload(profile.id, uri).fold(
                onSuccess = { resp -> poll(resp.id) },
                onFailure = { state = UiState.Error(it.message ?: "Upload failed") },
            )
        }
    }

    private fun poll(palmId: String) {
        viewModelScope.launch {
            palm.poll(palmId).collect { result ->
                result.fold(
                    onSuccess = { reading ->
                        state = when {
                            reading.status.isTerminal && reading.extracted_features != null -> UiState.Success(reading)
                            reading.status.name == "FAILED" -> UiState.Error("Couldn't analyse the palm. Try a clearer photo.")
                            else -> UiState.Working("Reading your palm…")
                        }
                    },
                    onFailure = { state = UiState.Error(it.message ?: "Couldn't fetch the result") },
                )
            }
        }
    }
}