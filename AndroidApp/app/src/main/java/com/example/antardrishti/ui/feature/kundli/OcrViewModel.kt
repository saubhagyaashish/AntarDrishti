package com.example.antardrishti.ui.feature.kundli

import android.net.Uri
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.example.antardrishti.data.remote.dto.OcrScanResponse
import com.example.antardrishti.data.repository.OcrRepository
import com.example.antardrishti.ui.UiState
import kotlinx.coroutines.launch

class OcrViewModel(private val ocr: OcrRepository) : ViewModel() {

    var state by mutableStateOf<UiState<OcrScanResponse>>(
        UiState.Empty("Pick a kundli screenshot and we'll read the birth details from it."),
    )
        private set
    var pickedUri by mutableStateOf<Uri?>(null)
        private set

    fun scan(uri: Uri) {
        pickedUri = uri
        viewModelScope.launch {
            state = UiState.Working("Reading the kundli…")
            ocr.scan(uri).fold(
                onSuccess = { resp -> poll(resp.id) },
                onFailure = { state = UiState.Error(it.message ?: "Upload failed") },
            )
        }
    }

    private fun poll(ocrId: String) {
        viewModelScope.launch {
            ocr.poll(ocrId).collect { result ->
                result.fold(
                    onSuccess = { scan ->
                        state = when {
                            scan.status.isTerminal && scan.extracted_data != null -> UiState.Success(scan)
                            scan.status.name == "FAILED" -> UiState.Error("Couldn't read the kundli. Try a clearer photo.")
                            else -> UiState.Working("Reading the kundli…")
                        }
                    },
                    onFailure = { state = UiState.Error(it.message ?: "Couldn't fetch the result") },
                )
            }
        }
    }
}