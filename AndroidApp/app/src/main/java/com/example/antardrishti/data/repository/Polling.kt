package com.example.antardrishti.data.repository

import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.flow
import kotlinx.coroutines.flow.flowOn
import kotlinx.coroutines.Dispatchers

/**
 * Polls a background-work GET endpoint, emitting each poll result until the work
 * reaches a terminal state (completed / failed / refunded) or [maxAttempts] is
 * hit. The API pattern: a creation POST returns 202 + an id; the client polls the
 * matching GET until `status` leaves `reserved`.
 *
 * The caller observes the flow and maps each emission to UI state — so the screen
 * can show "working…" then the final result, or surface a timeout if the job is
 * still `reserved` when the flow completes.
 */
inline fun <T> pollFlow(
    intervalMs: Long = 2_000L,
    maxAttempts: Int = 60,
    crossinline fetch: suspend () -> T,
    crossinline isTerminal: (T) -> Boolean,
): Flow<T> = flow {
    for (attempt in 1..maxAttempts) {
        val result = fetch()
        emit(result)
        if (isTerminal(result)) return@flow
        delay(intervalMs)
    }
}.flowOn(Dispatchers.IO)