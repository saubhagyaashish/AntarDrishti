package com.example.antardrishti.data.remote

import com.example.antardrishti.data.remote.dto.BirthProfileCreateRequest
import com.example.antardrishti.data.remote.dto.BirthProfileResponse
import com.example.antardrishti.data.remote.dto.ChartResult
import com.example.antardrishti.data.remote.dto.LoginRequest
import com.example.antardrishti.data.remote.dto.OcrScanResponse
import com.example.antardrishti.data.remote.dto.OrderCheckoutResponse
import com.example.antardrishti.data.remote.dto.PalmReadingResponse
import com.example.antardrishti.data.remote.dto.ReadingCreateRequest
import com.example.antardrishti.data.remote.dto.ReadingResponse
import com.example.antardrishti.data.remote.dto.RefreshRequest
import com.example.antardrishti.data.remote.dto.SignupRequest
import com.example.antardrishti.data.remote.dto.SubscriptionCheckoutResponse
import com.example.antardrishti.data.remote.dto.TeaserResponse
import com.example.antardrishti.data.remote.dto.TokenResponse
import okhttp3.MultipartBody
import retrofit2.http.Body
import retrofit2.http.DELETE
import retrofit2.http.GET
import retrofit2.http.Header
import retrofit2.http.Headers
import retrofit2.http.Multipart
import retrofit2.http.POST
import retrofit2.http.Part
import retrofit2.http.Path

interface AntarDrishtiApi {

    // ─────────────────────── Auth (no auth) ───────────────────────
    @Headers("No-Auth: true")
    @POST("auth/signup")
    suspend fun signup(@Body body: SignupRequest): TokenResponse

    @Headers("No-Auth: true")
    @POST("auth/login")
    suspend fun login(@Body body: LoginRequest): TokenResponse

    @Headers("No-Auth: true")
    @POST("auth/refresh")
    suspend fun refresh(@Body body: RefreshRequest): TokenResponse

    // ─────────────────────── Profiles ───────────────────────
    @POST("profiles")
    suspend fun createProfile(@Body body: BirthProfileCreateRequest): BirthProfileResponse

    @GET("profiles")
    suspend fun listProfiles(): List<BirthProfileResponse>

    @GET("profiles/{profile_id}/chart")
    suspend fun getChart(@Path("profile_id") profileId: String): ChartResult

    // ─────────────────────── Account ───────────────────────
    @DELETE("account")
    suspend fun deleteAccount(): Unit

    // ─────────────────────── Readings (202 + poll) ───────────────────────
    @POST("readings")
    suspend fun createReading(@Body body: ReadingCreateRequest): ReadingResponse

    @GET("readings/{reading_id}")
    suspend fun getReading(@Path("reading_id") readingId: String): ReadingResponse

    // ─────────────────────── OCR (multipart, 202 + poll) ───────────────────────
    @Multipart
    @POST("ocr/scan")
    suspend fun ocrScan(@Part file: MultipartBody.Part): OcrScanResponse

    @GET("ocr/scan/{ocr_id}")
    suspend fun getOcrScan(@Path("ocr_id") ocrId: String): OcrScanResponse

    // ─────────────────────── Palm (multipart, 202 + poll) ───────────────────────
    @Multipart
    @POST("profiles/{profile_id}/palm-reading")
    suspend fun uploadPalm(
        @Path("profile_id") profileId: String,
        @Part file: MultipartBody.Part,
    ): PalmReadingResponse

    @GET("palm-reading/{palm_id}")
    suspend fun getPalmReading(@Path("palm_id") palmId: String): PalmReadingResponse

    // ─────────────────────── Payments ───────────────────────
    @POST("payments/checkout/day-pass")
    suspend fun checkoutDayPass(): OrderCheckoutResponse

    @POST("payments/checkout/credits")
    suspend fun checkoutCredits(): OrderCheckoutResponse

    @POST("payments/checkout/subscription")
    suspend fun checkoutSubscription(): SubscriptionCheckoutResponse

    // ─────────────────────── Teaser (no auth) ───────────────────────
    @Headers("No-Auth: true")
    @GET("teaser/{sign}/{topic}")
    suspend fun getTeaser(
        @Path("sign") sign: Int,
        @Path("topic") topic: String,
    ): TeaserResponse
}