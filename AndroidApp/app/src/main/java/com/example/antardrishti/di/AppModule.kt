package com.example.antardrishti.di

import android.content.Context
import com.example.antardrishti.BuildConfig
import com.example.antardrishti.data.local.TokenStore
import com.example.antardrishti.data.remote.AntarDrishtiApi
import com.example.antardrishti.data.remote.AuthInterceptor
import com.example.antardrishti.data.remote.TokenAuthenticator
import com.example.antardrishti.data.repository.AuthRepository
import com.example.antardrishti.data.repository.OcrRepository
import com.example.antardrishti.data.repository.PalmRepository
import com.example.antardrishti.data.repository.PaymentsRepository
import com.example.antardrishti.data.repository.ProfilesRepository
import com.example.antardrishti.data.repository.ReadingsRepository
import com.example.antardrishti.data.repository.TeaserRepository
import com.example.antardrishti.ui.feature.auth.AuthViewModel
import com.example.antardrishti.ui.feature.consult.ConsultViewModel
import com.example.antardrishti.ui.feature.home.HomeViewModel
import com.example.antardrishti.ui.feature.kundli.ChartViewModel
import com.example.antardrishti.ui.feature.kundli.KundliViewModel
import com.example.antardrishti.ui.feature.kundli.OcrViewModel
import com.example.antardrishti.ui.feature.palmistry.PalmistryViewModel
import kotlinx.serialization.json.Json
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.logging.HttpLoggingInterceptor
import org.koin.androidx.viewmodel.dsl.viewModelOf
import org.koin.core.module.dsl.singleOf
import org.koin.dsl.module
import retrofit2.Retrofit
import retrofit2.converter.kotlinx.serialization.asConverterFactory
import java.util.concurrent.TimeUnit

val networkModule = module {
    single {
        Json {
            ignoreUnknownKeys = true
            coerceInputValues = true
            isLenient = true
        }
    }
    single { TokenStore(get()) }
    single { AuthInterceptor(get()) }
    single {
        val json = get<Json>()
        TokenAuthenticator(get(), json, BuildConfig.BACKEND_BASE_URL)
    }
    single {
        val logging = HttpLoggingInterceptor().apply {
            level = if (BuildConfig.DEBUG) HttpLoggingInterceptor.Level.BODY
            else HttpLoggingInterceptor.Level.NONE
        }
        OkHttpClient.Builder()
            .addInterceptor(get<AuthInterceptor>())
            .addInterceptor(logging)
            .authenticator(get<TokenAuthenticator>())
            .connectTimeout(30, TimeUnit.SECONDS)
            .readTimeout(60, TimeUnit.SECONDS)
            .writeTimeout(60, TimeUnit.SECONDS)
            .build()
    }
    single<AntarDrishtiApi> {
        val json = get<Json>()
        Retrofit.Builder()
            .baseUrl(BuildConfig.BACKEND_BASE_URL)
            .client(get())
            .addConverterFactory(json.asConverterFactory("application/json".toMediaType()))
            .build()
            .create(AntarDrishtiApi::class.java)
    }
}

val dataModule = module {
    singleOf(::AuthRepository)
    singleOf(::ProfilesRepository)
    singleOf(::ReadingsRepository)
    singleOf(::OcrRepository)
    singleOf(::PalmRepository)
    singleOf(::TeaserRepository)
    singleOf(::PaymentsRepository)
}

val viewModelModule = module {
    viewModelOf(::AuthViewModel)
    viewModelOf(::HomeViewModel)
    viewModelOf(::KundliViewModel)
    viewModelOf(::ChartViewModel)
    viewModelOf(::OcrViewModel)
    viewModelOf(::PalmistryViewModel)
    viewModelOf(::ConsultViewModel)
}

/** All Koin modules to start the app with. */
val appModules = listOf(networkModule, dataModule, viewModelModule)