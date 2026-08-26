package com.example.antardrishti.ui.feature.home

import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.example.antardrishti.data.remote.dto.ReadingTopic
import com.example.antardrishti.data.remote.dto.TeaserResponse
import com.example.antardrishti.data.repository.TeaserRepository
import com.example.antardrishti.ui.UiState
import kotlinx.coroutines.launch

class HomeViewModel(private val teaser: TeaserRepository) : ViewModel() {

    var sign by mutableStateOf(0)         // 0-11 sidereal Rashi
        private set
    var topic by mutableStateOf(ReadingTopic.GENERAL)
        private set
    var state by mutableStateOf<UiState<TeaserResponse>>(UiState.Loading)
        private set

    init { load() }

    fun chooseSign(s: Int) { sign = s; load() }
    fun chooseTopic(t: ReadingTopic) { topic = t; load() }

    fun load() {
        viewModelScope.launch {
            state = UiState.Loading
            teaser.get(sign, topic).fold(
                onSuccess = { state = UiState.Success(it) },
                onFailure = { state = UiState.Error(it.message ?: "Couldn't load today's reading") },
            )
        }
    }
}