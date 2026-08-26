package com.example.antardrishti.data.repository

import com.example.antardrishti.data.DataError
import com.example.antardrishti.data.remote.dto.ErrorDto
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.flow
import kotlinx.coroutines.flow.flowOn
import kotlinx.coroutines.withContext
import kotlinx.serialization.json.Json
import retrofit2.HttpException
import java.io.IOException

/**
 * Shared error-boundary helper. Repositories call [safe] around each Retrofit
 * call; platform exceptions (IOException / HttpException) are caught and remapped
 * to [DataError] so Retrofit types never reach the ViewModel. The server's
 * `{ "detail": "..." }` error body is decoded when present so messages are specific.
 */
abstract class RepositoryBase(protected val json: Json) {

    protected suspend fun <T> safe(block: suspend () -> T): Result<T> = withContext(Dispatchers.IO) {
        try {
            Result.success(block())
        } catch (e: IOException) {
            Result.failure(DataError.Network(e))
        } catch (e: HttpException) {
            val detail = runCatching {
                json.decodeFromString(ErrorDto.serializer(), e.response()?.errorBody()?.string().orEmpty()).detail
            }.getOrNull()
            Result.failure(DataError.fromStatus(e.code(), detail))
        } catch (e: Exception) {
            Result.failure(DataError.Unknown(e))
        }
    }

    /**
     * Polls a background-work GET endpoint, emitting a [Result] per attempt. Stops
     * when the work reaches a terminal state (per [isTerminal]) or when a fetch
     * fails — so a server error surfaces once as a [DataError] instead of looping.
     */
    protected fun <T> pollResults(
        intervalMs: Long = 2_000L,
        maxAttempts: Int = 60,
        fetch: suspend () -> T,
        isTerminal: (T) -> Boolean,
    ): Flow<Result<T>> = flow {
        for (attempt in 1..maxAttempts) {
            val result = safe { fetch() }
            emit(result)
            val done = result.fold(onSuccess = { isTerminal(it) }, onFailure = { true })
            if (done) return@flow
            delay(intervalMs)
        }
    }.flowOn(Dispatchers.IO)
}