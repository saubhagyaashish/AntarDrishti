package com.example.antardrishti.ui.feature.kundli

import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.example.antardrishti.data.remote.dto.ChartResult
import com.example.antardrishti.data.repository.ProfilesRepository
import com.example.antardrishti.ui.UiState
import kotlinx.coroutines.launch

class ChartViewModel(private val profiles: ProfilesRepository) : ViewModel() {

    var state by mutableStateOf<UiState<ChartResult>>(UiState.Loading)
        private set

    fun load(profileId: String) {
        viewModelScope.launch {
            state = UiState.Loading
            profiles.chart(profileId).fold(
                onSuccess = { state = UiState.Success(it) },
                onFailure = { state = UiState.Error(it.message ?: "Couldn't compute the chart") },
            )
        }
    }
}