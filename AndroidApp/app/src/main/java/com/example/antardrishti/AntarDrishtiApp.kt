package com.example.antardrishti

import android.app.Application
import com.example.antardrishti.di.appModules
import org.koin.android.ext.koin.androidContext
import org.koin.core.context.startKoin

class AntarDrishtiApp : Application() {
    override fun onCreate() {
        super.onCreate()
        startKoin {
            androidContext(this@AntarDrishtiApp)
            modules(appModules)
        }
    }
}