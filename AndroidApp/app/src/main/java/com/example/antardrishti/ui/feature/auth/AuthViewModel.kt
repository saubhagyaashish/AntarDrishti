package com.example.antardrishti.ui.feature.auth

import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.example.antardrishti.data.repository.AuthRepository
import kotlinx.coroutines.launch

class AuthViewModel(private val auth: AuthRepository) : ViewModel() {

    enum class Mode { Login, SignUp }

    var email by mutableStateOf("")
        private set
    var password by mutableStateOf("")
        private set
    var mode by mutableStateOf(Mode.Login)
        private set
    var busy by mutableStateOf(false)
        private set
    var error by mutableStateOf<String?>(null)
        private set

    fun onEmailChange(v: String) { email = v; error = null }
    fun onPasswordChange(v: String) { password = v; error = null }
    fun toggleMode() { mode = if (mode == Mode.Login) Mode.SignUp else Mode.Login; error = null }

    fun submit() {
        if (email.isBlank() || password.isBlank()) {
            error = "Enter your email and password"
            return
        }
        viewModelScope.launch {
            busy = true
            error = null
            val result = if (mode == Mode.Login) auth.login(email, password) else auth.signup(email, password)
            busy = false
            result.fold(
                onSuccess = {
                    // accessTokenFlow emits → AppRoot swaps to the main shell.
                },
                onFailure = { error = it.message },
            )
        }
    }
}