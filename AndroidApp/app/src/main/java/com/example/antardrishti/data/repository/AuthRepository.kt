package com.example.antardrishti.data.repository

import com.example.antardrishti.data.local.TokenStore
import com.example.antardrishti.data.remote.AntarDrishtiApi
import com.example.antardrishti.data.remote.dto.LoginRequest
import com.example.antardrishti.data.remote.dto.SignupRequest
import kotlinx.coroutines.flow.Flow
import kotlinx.serialization.json.Json

class AuthRepository(
    private val api: AntarDrishtiApi,
    private val tokenStore: TokenStore,
    json: Json,
) : RepositoryBase(json) {

    /** Non-null access token ⇒ the user is signed in. */
    val accessTokenFlow: Flow<String?> = tokenStore.accessTokenFlow

    suspend fun signup(email: String, password: String): Result<Unit> = safe {
        val tokens = api.signup(SignupRequest(email, password))
        tokenStore.save(tokens.access_token, tokens.refresh_token)
    }

    suspend fun login(email: String, password: String): Result<Unit> = safe {
        val tokens = api.login(LoginRequest(email, password))
        tokenStore.save(tokens.access_token, tokens.refresh_token)
    }

    suspend fun logout() {
        tokenStore.clear()
    }

    /**
     * Debug-only convenience: sign in (or sign up) a fixed dev account so the
     * login screen can be skipped entirely in local builds. No-op if a token
     * is already present. Only ever call this from a BuildConfig.DEBUG path —
     * release builds must go through the real AuthScreen.
     */
    suspend fun ensureDevSignIn() {
        if (tokenStore.currentAccessToken() != null) return
        // Try login first (the dev account may exist from a prior run); fall
        // back to signup on the first ever launch. Both persist tokens on success,
        // which makes accessTokenFlow emit and swap the UI into the main shell.
        if (login(DEV_EMAIL, DEV_PASSWORD).isFailure) {
            signup(DEV_EMAIL, DEV_PASSWORD)
        }
    }

    private companion object {
        const val DEV_EMAIL = "dev@antardrishti.example"
        const val DEV_PASSWORD = "Devpass123"
    }
}