package com.example.antardrishti.data.remote

import com.example.antardrishti.data.local.TokenStore
import com.example.antardrishti.data.remote.dto.RefreshRequest
import kotlinx.serialization.json.Json
import okhttp3.Authenticator
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import okhttp3.Response
import okio.IOException

/**
 * On a 401, tries once to exchange the refresh token for a new pair and retry the
 * original request. Uses a bare [OkHttpClient] (no [AuthInterceptor], no
 * authenticator) for the refresh call so it can't recurse. If there's no refresh
 * token, the original call was public, or the refresh itself fails, the 401 is
 * returned to the caller untouched.
 */
class TokenAuthenticator(
    private val tokenStore: TokenStore,
    private val json: Json,
    private val baseUrl: String,
) : Authenticator {

    private val refreshClient by lazy { OkHttpClient.Builder().build() }

    override fun authenticate(route: okhttp3.Route?, response: Response): Request? {
        // Don't retry public endpoints (e.g. login genuinely failing) or a second time.
        if (response.request.header(AuthInterceptor.NO_AUTH_HEADER) != null) return null
        if (response.request.header(RETRIED_HEADER) != null) return null

        val refreshToken = tokenStore.currentRefreshToken() ?: return null
        val newAccess = refreshToken(refreshToken) ?: return null

        return response.request.newBuilder()
            .header("Authorization", "Bearer $newAccess")
            .header(RETRIED_HEADER, "1")
            .build()
    }

    private fun refreshToken(refreshToken: String): String? {
        val body = json.encodeToString(RefreshRequest.serializer(), RefreshRequest(refreshToken))
            .toRequestBody("application/json".toMediaType())
        val request = Request.Builder()
            .url("${baseUrl.trimEnd('/')}/auth/refresh")
            .post(body)
            .build()
        return try {
            refreshClient.newCall(request).execute().use { resp ->
                if (!resp.isSuccessful) return null
                val parsed = json.decodeFromString(
                    com.example.antardrishti.data.remote.dto.TokenResponse.serializer(),
                    resp.body?.string().orEmpty(),
                )
                tokenStore.persist(parsed.access_token, parsed.refresh_token)
                parsed.access_token
            }
        } catch (_: IOException) {
            null
        } catch (_: Exception) {
            null
        }
    }

    private companion object {
        const val RETRIED_HEADER = "X-Auth-Retried"
    }
}