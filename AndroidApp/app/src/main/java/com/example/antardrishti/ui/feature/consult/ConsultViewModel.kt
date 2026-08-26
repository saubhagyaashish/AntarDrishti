package com.example.antardrishti.ui.feature.consult

import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.example.antardrishti.data.DataError
import com.example.antardrishti.data.remote.dto.BirthProfileResponse
import com.example.antardrishti.data.remote.dto.ReadingResponse
import com.example.antardrishti.data.remote.dto.ReadingTopic
import com.example.antardrishti.data.repository.PaymentsRepository
import com.example.antardrishti.data.repository.ProfilesRepository
import com.example.antardrishti.data.repository.ReadingsRepository
import com.example.antardrishti.ui.UiState
import kotlinx.coroutines.launch

class ConsultViewModel(
    private val readings: ReadingsRepository,
    private val profiles: ProfilesRepository,
    private val payments: PaymentsRepository,
) : ViewModel() {

    var profilesState by mutableStateOf<UiState<List<BirthProfileResponse>>>(UiState.Loading)
        private set
    var selectedProfile by mutableStateOf<BirthProfileResponse?>(null)
        private set
    var topic by mutableStateOf(ReadingTopic.GENERAL)
        private set
    var state by mutableStateOf<UiState<ReadingResponse>>(
        UiState.Empty("Pick a topic and request a personalised reading."),
    )
        private set
    var showUpsell by mutableStateOf(false)
        private set
    var payMessage by mutableStateOf<String?>(null)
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
                        profilesState = UiState.Empty("Add a birth profile first to get a reading.")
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
    fun selectTopic(t: ReadingTopic) { topic = t; showUpsell = false }

    fun requestReading() {
        val profile = selectedProfile
        if (profile == null) {
            state = UiState.Error("Pick a birth profile first", retryable = false)
            return
        }
        viewModelScope.launch {
            state = UiState.Working("Generating your ${topic.key} reading…")
            showUpsell = false
            readings.create(profile.id, topic).fold(
                onSuccess = { resp -> poll(resp.id) },
                onFailure = { err ->
                    showUpsell = err is DataError.PaymentRequired
                    state = UiState.Error(err.message ?: "Couldn't start the reading", retryable = !showUpsell)
                },
            )
        }
    }

    private fun poll(readingId: String) {
        viewModelScope.launch {
            readings.poll(readingId).collect { result ->
                result.fold(
                    onSuccess = { reading ->
                        state = when {
                            reading.status.isTerminal && reading.generated_text != null -> UiState.Success(reading)
                            reading.status.name == "FAILED" -> UiState.Error("The reading couldn't be generated. Try again.")
                            else -> UiState.Working("Generating your ${topic.key} reading…")
                        }
                    },
                    onFailure = {
                        showUpsell = it is DataError.PaymentRequired
                        state = UiState.Error(it.message ?: "Couldn't fetch the reading", retryable = !showUpsell)
                    },
                )
            }
        }
    }

    fun dismissUpsell() { showUpsell = false }

    fun buyDayPass() {
        viewModelScope.launch {
            payments.dayPass().fold(
                onSuccess = { payMessage = "Day pass ordered (${it.order_id}). Hand off to Razorpay to complete ₹${it.amount / 100}." },
                onFailure = { payMessage = it.message },
            )
        }
    }

    fun buyCredits() {
        viewModelScope.launch {
            payments.credits().fold(
                onSuccess = { payMessage = "Credit pack ordered (${it.order_id}). Hand off to Razorpay to complete." },
                onFailure = { payMessage = it.message },
            )
        }
    }

    fun buySubscription() {
        viewModelScope.launch {
            payments.subscription().fold(
                onSuccess = { payMessage = "Subscription created (${it.subscription_id}). Hand off to Razorpay to complete." },
                onFailure = { payMessage = it.message },
            )
        }
    }
}