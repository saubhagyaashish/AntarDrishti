package com.example.antardrishti.ui.feature.auth

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.unit.dp
import com.example.antardrishti.ui.components.AppLogoIcon
import com.example.antardrishti.ui.components.MandalaWatermark
import com.example.antardrishti.ui.components.ScreenBackground
import com.example.antardrishti.ui.components.VedicPrimaryButton
import com.example.antardrishti.ui.components.VedicTextField
import com.example.antardrishti.ui.theme.SacredMaroon
import org.koin.androidx.compose.koinViewModel

@Composable
fun AuthScreen(vm: AuthViewModel = koinViewModel()) {
    ScreenBackground {
        // The first-impression screen: prominent mandala behind the wordmark.
        MandalaWatermark(
            modifier = Modifier
                .align(Alignment.Center)
                .size(340.dp),
            alpha = 0.07f,
        )
        Column(
            modifier = Modifier.fillMaxSize().padding(horizontal = 28.dp, vertical = 40.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
        ) {
            AppLogoIcon(size = 88.dp)
            Text("अन्तर्दृष्टि", style = MaterialTheme.typography.displayMedium, color = SacredMaroon)
            Text(
                "AntarDrishti — Vedic Jyotish",
                style = MaterialTheme.typography.titleLarge,
                color = MaterialTheme.colorScheme.onBackground,
            )
            Spacer(Modifier.height(24.dp))

            Text(
                if (vm.mode == AuthViewModel.Mode.Login) "Welcome back" else "Create your account",
                style = MaterialTheme.typography.headlineMedium,
                fontWeight = FontWeight.SemiBold,
                color = SacredMaroon,
                modifier = Modifier.fillMaxWidth(),
            )

            VedicTextField(
                value = vm.email,
                onValueChange = vm::onEmailChange,
                label = "Email",
            )
            VedicTextField(
                value = vm.password,
                onValueChange = vm::onPasswordChange,
                label = "Password",
                visualTransformation = PasswordVisualTransformation(),
            )

            vm.error?.let {
                Text(it, color = MaterialTheme.colorScheme.error, style = MaterialTheme.typography.bodyMedium)
            }

            VedicPrimaryButton(
                onClick = vm::submit,
                enabled = !vm.busy,
                modifier = Modifier.fillMaxWidth().height(52.dp),
            ) {
                if (vm.busy) {
                    CircularProgressIndicator(modifier = Modifier.size(20.dp), strokeWidth = 2.dp, color = Color.White)
                } else {
                    Text(
                        if (vm.mode == AuthViewModel.Mode.Login) "Sign in" else "Sign up",
                        style = MaterialTheme.typography.labelLarge,
                    )
                }
            }

            TextButton(onClick = vm::toggleMode) {
                Text(
                    if (vm.mode == AuthViewModel.Mode.Login) "New here? Create an account" else "Already have an account? Sign in",
                    color = SacredMaroon,
                )
            }
        }
    }
}
