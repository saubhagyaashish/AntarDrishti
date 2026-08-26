package com.example.antardrishti.ui.theme

import androidx.compose.ui.graphics.Color

// ── Vedic Harmony palette (Stitch design system — Digital Vedic Jyotish) ──
// "Simplistic Indian Traditional": sacred manuscript feel. Soft Cream ground,
// Deep Saffron for action, Sacred Maroon for structure, Marigold Gold for
// accents and borders.

// Brand anchors
val SacredMaroon = Color(0xFF800000)
val DeepSaffron = Color(0xFFFF9933)
val MarigoldGold = Color(0xFFFFD700)
val SoftCream = Color(0xFFFFFDD0)

// M3 role tokens (designTheme.designMd)
val Primary = Color(0xFF8F4E00)
val PrimaryContainer = Color(0xFFFF9933)
val OnPrimaryContainer = Color(0xFF693800)
val Background = Color(0xFFFEFCCF)
val Surface = Color(0xFFFEFCCF)
val OnSurface = Color(0xFF1D1D03)
val OnSurfaceVariant = Color(0xFF554336)
val Secondary = Color(0xFF705D00)
val SecondaryContainer = Color(0xFFFCD400)
val OnSecondaryContainer = Color(0xFF6E5C00)
val Tertiary = Color(0xFFB22B1D)
val Outline = Color(0xFF887364)
val OutlineVariant = Color(0xFFDBC2B0)
val SurfaceContainerLow = Color(0xFFF8F6C9)
val SurfaceContainer = Color(0xFFF2F0C4)
val SurfaceContainerHigh = Color(0xFFECEABE)
val SurfaceContainerHighest = Color(0xFFE6E5B9)
val ErrorRed = Color(0xFFBA1A1A)

// App-specific tonal extensions used by the shared Vedic components
val VedicGoldBorder = MarigoldGold
val WarmShadow = SacredMaroon.copy(alpha = 0.05f)
val MandalaTint = SacredMaroon.copy(alpha = 0.04f)
val ChipFill = DeepSaffron.copy(alpha = 0.12f)
val SaffronGlow = DeepSaffron.copy(alpha = 0.15f)
val ChartHighlight = DeepSaffron.copy(alpha = 0.15f)
