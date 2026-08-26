package com.example.antardrishti.data

/**
 * Domain error taxonomy. The repository (the error boundary) catches platform
 * exceptions (IOException / HttpException) and remaps them to these types so
 * Retrofit/OkHttp types never reach the ViewModel.
 */
sealed class DataError(message: String, cause: Throwable? = null) : Exception(message, cause) {
    class Network(cause: Throwable) : DataError("Check your connection and try again", cause)
    class Server(val code: Int, message: String?) : DataError("Server error $code: ${message ?: ""}")
    class Auth(message: String?) : DataError(message ?: "Sign in again to continue")
    class NotFound(message: String?) : DataError(message ?: "We couldn't find that")
    class PaymentRequired(message: String?) : DataError(message ?: "This needs a day pass or credits")
    class Conflict(message: String?) : DataError(message ?: "That email is already registered")
    class Validation(message: String?) : DataError(message ?: "Some details need correcting")
    class Local(cause: Throwable) : DataError("Couldn't save locally", cause)
    class Unknown(cause: Throwable?) : DataError("Something went wrong", cause)

    companion object {
        /** Map an HTTP status code + server `detail` to the most specific DataError. */
        fun fromStatus(code: Int, detail: String?): DataError = when (code) {
            401 -> Auth(detail)
            402 -> PaymentRequired(detail)
            404 -> NotFound(detail)
            409 -> Conflict(detail)
            422 -> Validation(detail)
            in 500..599 -> Server(code, detail)
            else -> Server(code, detail)
        }
    }
}