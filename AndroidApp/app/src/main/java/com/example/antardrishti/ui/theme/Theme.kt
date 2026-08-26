package com.example.antardrishti.ui.theme

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable

// Brand palette is intentional for this brief, so dynamic color is off — the
// Vedic night-sky + saffron identity should hold across devices.

private val DarkColors = darkColorScheme(
    primary = Saffron,
    onPrimary = IndigoDeep,
    primaryContainer = SaffronDark,
    onPrimaryContainer = Cream,
    secondary = Maroon,
    onSecondary = Cream,
    tertiary = Saffron,
    background = IndigoNight,
    onBackground = Cream,
    surface = IndigoDeep,
    onSurface = Cream,
    surfaceVariant = IndigoNight,
    onSurfaceVariant = CreamMuted,
    outline = LineDark,
)

private val LightColors = lightColorScheme(
    primary = Maroon,
    onPrimary = Cream,
    primaryContainer = Saffron,
    onPrimaryContainer = IndigoDeep,
    secondary = SaffronDark,
    onSecondary = Cream,
    tertiary = SaffronDark,
    background = Cream,
    onBackground = Ink,
    surface = Cream,
    onSurface = Ink,
    surfaceVariant = CreamMuted,
    onSurfaceVariant = InkMuted,
    outline = Line,
)

@Composable
fun AntarDrishtiAppTheme(
    darkTheme: Boolean = androidx.compose.foundation.isSystemInDarkTheme(),
    content: @Composable () -> Unit,
) {
    MaterialTheme(
        colorScheme = if (darkTheme) DarkColors else LightColors,
        typography = Typography,
        content = content,
    )
}