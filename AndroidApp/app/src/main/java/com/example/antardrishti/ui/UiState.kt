package com.example.antardrishti.ui

/**
 * Generic screen state. ViewModels expose [UiState] of their content; the screen
 * maps each branch to the matching composable (loading spinner, content, or an
 * error/empty state that invites action).
 */
sealed interface UiState<out T> {
    data object Loading : UiState<Nothing>
    data class Working(val message: String) : UiState<Nothing>
    data class Success<T>(val data: T) : UiState<T>
    data class Error(val message: String, val retryable: Boolean = true) : UiState<Nothing>
    data class Empty(val message: String) : UiState<Nothing>
}