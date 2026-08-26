package com.example.antardrishti.ui.feature.kundli

import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.example.antardrishti.data.remote.dto.BirthProfileResponse
import com.example.antardrishti.data.repository.ProfilesRepository
import com.example.antardrishti.ui.UiState
import kotlinx.coroutines.launch

class KundliViewModel(private val profiles: ProfilesRepository) : ViewModel() {

    var state by mutableStateOf<UiState<List<BirthProfileResponse>>>(UiState.Loading)
        private set

    // Create-profile form
    var showCreate by mutableStateOf(false)
        private set
    var label by mutableStateOf("Self"); private set
    var birthDate by mutableStateOf(""); private set
    var birthTime by mutableStateOf(""); private set
    var birthPlace by mutableStateOf(""); private set
    var creating by mutableStateOf(false); private set
    var formError by mutableStateOf<String?>(null); private set

    init {
        observeProfiles()
        load()
    }

    private fun observeProfiles() {
        viewModelScope.launch {
            profiles.profilesFlow.collect { list ->
                if (list != null) {
                    state = if (list.isEmpty()) UiState.Empty("No birth profiles yet. Add one to cast a chart.")
                    else UiState.Success(list)
                }
            }
        }
    }

    fun load() {
        viewModelScope.launch {
            if (state !is UiState.Success) {
                state = UiState.Loading
            }
            profiles.refresh().fold(
                onSuccess = { /* profilesFlow observer updates state */ },
                onFailure = {
                    if (state !is UiState.Success) {
                        state = UiState.Error(it.message ?: "Couldn't load profiles")
                    }
                },
            )
        }
    }

    fun openCreate() { showCreate = true; formError = null }
    fun cancelCreate() { showCreate = false }
    fun onLabel(v: String) { label = v; formError = null }
    fun onBirthDate(v: String) { birthDate = v; formError = null }
    fun onBirthTime(v: String) { birthTime = v; formError = null }
    fun onBirthPlace(v: String) { birthPlace = v; formError = null }

    fun create() {
        if (birthDate.isBlank() || birthTime.isBlank() || birthPlace.isBlank()) {
            formError = "Date, time, and place of birth are needed"
            return
        }
        viewModelScope.launch {
            creating = true
            formError = null
            profiles.create(label.ifBlank { "Self" }, birthDate, birthTime, birthPlace).fold(
                onSuccess = {
                    creating = false
                    showCreate = false
                    birthDate = ""; birthTime = ""; birthPlace = ""
                    load()
                },
                onFailure = {
                    creating = false
                    formError = it.message
                },
            )
        }
    }
}