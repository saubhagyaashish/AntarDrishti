package com.example.antardrishti.data.local

import android.content.Context
import androidx.datastore.core.DataStore
import androidx.datastore.preferences.core.Preferences
import androidx.datastore.preferences.core.edit
import androidx.datastore.preferences.core.stringPreferencesKey
import androidx.datastore.preferences.preferencesDataStore
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.map
import kotlinx.coroutines.launch

private val Context.authDataStore: DataStore<Preferences> by preferencesDataStore(name = "auth_tokens")

/**
 * Persists the JWT access/refresh pair in DataStore and keeps a volatile in-memory
 * copy so the OkHttp [com.example.antardrishti.data.remote.AuthInterceptor] (which
 * runs on a non-suspending thread) can read the current token synchronously.
 */
class TokenStore(private val context: Context) {

    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.IO)

    @Volatile private var cachedAccess: String? = null
    @Volatile private var cachedRefresh: String? = null

    init {
        scope.launch {
            context.authDataStore.data.collect { prefs ->
                cachedAccess = prefs[ACCESS]
                cachedRefresh = prefs[REFRESH]
            }
        }
    }

    val accessTokenFlow: Flow<String?> = context.authDataStore.data.map { it[ACCESS] }
    val refreshTokenFlow: Flow<String?> = context.authDataStore.data.map { it[REFRESH] }

    /** Synchronous access for the OkHttp interceptor. */
    fun currentAccessToken(): String? = cachedAccess
    fun currentRefreshToken(): String? = cachedRefresh

    suspend fun save(accessToken: String, refreshToken: String) {
        context.authDataStore.edit { prefs ->
            prefs[ACCESS] = accessToken
            prefs[REFRESH] = refreshToken
        }
    }

    /**
     * Non-suspending write for the [com.example.antardrishti.data.remote.TokenAuthenticator]:
     * updates the in-memory cache immediately (so the retried request and any racing
     * ones see the new token) and persists to DataStore on a background coroutine.
     */
    fun persist(accessToken: String, refreshToken: String) {
        cachedAccess = accessToken
        cachedRefresh = refreshToken
        scope.launch { save(accessToken, refreshToken) }
    }

    suspend fun clear() {
        context.authDataStore.edit { it.clear() }
    }

    private companion object {
        val ACCESS = stringPreferencesKey("access_token")
        val REFRESH = stringPreferencesKey("refresh_token")
    }
}