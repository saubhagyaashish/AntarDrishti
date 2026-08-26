package com.example.antardrishti.data.remote

import com.example.antardrishti.data.local.TokenStore
import okhttp3.Interceptor
import okhttp3.Response

/**
 * Adds `Authorization: Bearer <access token>` to every request except those marked
 * `@Headers("No-Auth: true")` (auth/refresh/teaser). The client is shared between
 * authenticated and public endpoints, so when no token is available we proceed
 * without the header rather than throwing — the public endpoints still work, and
 * authenticated ones surface a clean 401 that [TokenAuthenticator] handles.
 */
class AuthInterceptor(private val tokenStore: TokenStore) : Interceptor {
    override fun intercept(chain: Interceptor.Chain): Response {
        val request = chain.request()
        val isPublic = request.header(NO_AUTH_HEADER) != null

        val builder = request.newBuilder()
        if (isPublic) {
            builder.removeHeader(NO_AUTH_HEADER)
        } else {
            tokenStore.currentAccessToken()?.let { token ->
                builder.header("Authorization", "Bearer $token")
            }
        }
        return chain.proceed(builder.build())
    }

    companion object {
        const val NO_AUTH_HEADER = "No-Auth"
    }
}