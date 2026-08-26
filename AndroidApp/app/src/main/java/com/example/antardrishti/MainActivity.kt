package com.example.antardrishti

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import com.example.antardrishti.ui.navigation.AppRoot
import com.example.antardrishti.ui.theme.AntarDrishtiAppTheme

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        setContent {
            AntarDrishtiAppTheme {
                AppRoot()
            }
        }
    }
}