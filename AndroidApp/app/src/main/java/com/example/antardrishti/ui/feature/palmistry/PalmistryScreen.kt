package com.example.antardrishti.ui.feature.palmistry

import androidx.compose.animation.core.FastOutSlowInEasing
import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.AutoGraph
import androidx.compose.material.icons.outlined.BackHand
import androidx.compose.material.icons.outlined.FavoriteBorder
import androidx.compose.material.icons.outlined.KeyboardArrowDown
import androidx.compose.material.icons.outlined.PhotoCamera
import androidx.compose.material.icons.outlined.Psychology
import androidx.compose.material.icons.outlined.Timeline
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.PathEffect
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import coil3.compose.AsyncImage
import com.example.antardrishti.ui.UiState
import com.example.antardrishti.ui.components.EmptyState
import com.example.antardrishti.ui.components.ErrorState
import com.example.antardrishti.ui.components.PhotoPicker
import com.example.antardrishti.ui.components.ScreenBackground
import com.example.antardrishti.ui.components.SectionHeader
import com.example.antardrishti.ui.components.VedicCard
import com.example.antardrishti.ui.components.VedicDropdownSelector
import com.example.antardrishti.ui.components.VedicPrimaryButton
import com.example.antardrishti.ui.theme.DeepSaffron
import com.example.antardrishti.ui.theme.MarigoldGold
import com.example.antardrishti.ui.theme.SacredMaroon
import org.koin.androidx.compose.koinViewModel

@Composable
fun PalmistryScreen(
    onNavigateToKundli: (() -> Unit)? = null,
    onNavigateToConsult: (() -> Unit)? = null,
    vm: PalmistryViewModel = koinViewModel(),
) {
    LaunchedEffect(Unit) { vm.loadProfiles() }
    val scroll = rememberScrollState()
    var trigger by remember { mutableStateOf(false) }
    PhotoPicker(
        trigger = trigger,
        title = "Scan Palm Photo",
        subtitle = "Click with camera or select from Google Photos / Gallery",
        onDismiss = { trigger = false },
        onPicked = { uri ->
            trigger = false
            vm.analyse(uri)
        },
    )

    val isScanning = vm.state is UiState.Working
    val isComplete = vm.state is UiState.Success

    ScreenBackground {
        Column(
            modifier = Modifier.fillMaxSize().verticalScroll(scroll).padding(horizontal = 24.dp, vertical = 16.dp),
            verticalArrangement = Arrangement.spacedBy(16.dp),
        ) {
            Text(
                "AI Palm Reading",
                style = MaterialTheme.typography.headlineLarge,
                color = SacredMaroon,
                modifier = Modifier.padding(top = 8.dp),
            )
            Text(
                "Align your palm within the sacred geometry to reveal your destiny.",
                style = MaterialTheme.typography.bodyMedium,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )

            // Profile selector
            when (val ps = vm.profilesState) {
                is UiState.Success -> {
                    val labels = ps.data.map { it.label }
                    val selIdx = ps.data.indexOfFirst { it.id == vm.selectedProfile?.id }.coerceAtLeast(0)
                    VedicDropdownSelector(
                        label = "Profile: ",
                        selectedText = vm.selectedProfile?.label ?: "—",
                        options = labels,
                        selectedIndex = selIdx,
                        onOptionSelected = { idx -> if (idx in ps.data.indices) vm.selectProfile(ps.data[idx]) },
                    )
                }
                is UiState.Empty -> EmptyState(
                    message = ps.message,
                    actionLabel = if (onNavigateToKundli != null) "Add birth profile" else "Refresh",
                    onAction = onNavigateToKundli ?: vm::loadProfiles,
                )
                is UiState.Error -> ErrorState(ps.message, vm::loadProfiles)
                else -> {}
            }

            // Reference-styled animated scanner viewfinder
            PalmScannerViewfinder(
                pickedUri = vm.pickedUri,
                isScanning = isScanning,
                isComplete = isComplete,
                onTap = { trigger = true },
            )

            VedicPrimaryButton(
                onClick = { trigger = true },
                enabled = vm.selectedProfile != null && !isScanning,
                modifier = Modifier.fillMaxWidth().height(52.dp),
            ) {
                Text(
                    text = when {
                        isScanning -> "Analyzing Palm Lines…"
                        isComplete -> "Scan Another Palm Photo"
                        vm.pickedUri != null -> "Retake Palm Photo"
                        else -> "Capture / Select Palm Photo"
                    },
                    style = MaterialTheme.typography.labelLarge,
                )
            }

            when (val s = vm.state) {
                is UiState.Empty -> EmptyState(s.message)
                is UiState.Error -> ErrorState(s.message, onRetry = { trigger = true })
                is UiState.Success -> PalmFeaturesCard(
                    features = s.data.extracted_features,
                    onNavigateToConsult = onNavigateToConsult,
                )
                else -> {}
            }
        }
    }
}

/**
 * Animated Palm Scanner Viewfinder matching the reference design:
 * - Corner bracket L-accents
 * - Inner dashed rounded rectangle guide
 * - Center sacred yantra / diamond reticle
 * - Top floating "Scanning..." badge
 * - Smooth vertical laser scanning beam moving up and down continuously until complete
 */
@Composable
private fun PalmScannerViewfinder(
    pickedUri: Any?,
    isScanning: Boolean,
    isComplete: Boolean,
    onTap: () -> Unit,
    modifier: Modifier = Modifier,
) {
    val infiniteTransition = rememberInfiniteTransition(label = "palm_scanner")

    // Scanning laser line vertical travel (from 12% to 88% height)
    val scanProgress by infiniteTransition.animateFloat(
        initialValue = 0.12f,
        targetValue = 0.88f,
        animationSpec = infiniteRepeatable(
            animation = tween(durationMillis = 2200, easing = FastOutSlowInEasing),
            repeatMode = RepeatMode.Reverse,
        ),
        label = "scan_line_y",
    )

    // Pulsing alpha for the indicator dot and reticle glow
    val pulseAlpha by infiniteTransition.animateFloat(
        initialValue = 0.35f,
        targetValue = 1.0f,
        animationSpec = infiniteRepeatable(
            animation = tween(durationMillis = 900, easing = LinearEasing),
            repeatMode = RepeatMode.Reverse,
        ),
        label = "pulse_alpha",
    )

    // The scan line runs in the viewfinder before photo selection, and during analysis, until the report is ready
    val scanLineActive = !isComplete

    Card(
        shape = RoundedCornerShape(20.dp),
        colors = CardDefaults.cardColors(
            containerColor = MaterialTheme.colorScheme.surfaceVariant.copy(alpha = 0.45f),
        ),
        border = BorderStroke(1.5.dp, MarigoldGold.copy(alpha = 0.65f)),
        modifier = modifier
            .fillMaxWidth()
            .height(390.dp)
            .clickable(onClick = onTap),
    ) {
        Box(modifier = Modifier.fillMaxSize()) {
            // ── 1. Palm Photo or Elegant Camera Placeholder ──
            if (pickedUri != null) {
                AsyncImage(
                    model = pickedUri,
                    contentDescription = "Selected palm",
                    contentScale = ContentScale.Crop,
                    modifier = Modifier.fillMaxSize().clip(RoundedCornerShape(20.dp)),
                )
            } else {
                Box(
                    modifier = Modifier
                        .fillMaxSize()
                        .background(
                            Brush.verticalGradient(
                                listOf(
                                    Color(0xFFFFF9E6).copy(alpha = 0.85f),
                                    Color(0xFFFFF1D0).copy(alpha = 0.95f),
                                )
                            )
                        ),
                    contentAlignment = Alignment.Center,
                ) {
                    Icon(
                        imageVector = Icons.Outlined.BackHand,
                        contentDescription = null,
                        tint = DeepSaffron.copy(alpha = 0.18f),
                        modifier = Modifier.size(240.dp),
                    )
                }
            }

            // ── 2. Subtle Dark/Warm Vignette for enhanced line contrast ──
            Box(
                modifier = Modifier
                    .fillMaxSize()
                    .background(
                        Brush.radialGradient(
                            colors = listOf(
                                Color.Transparent,
                                Color(0xFF2C1810).copy(alpha = if (pickedUri != null) 0.22f else 0.04f),
                            ),
                        )
                    )
            )

            // ── 3. Sacred Geometry Overlay Canvas (Corners, Dashed Guide, Center Reticle, Laser Bar) ──
            Canvas(modifier = Modifier.fillMaxSize()) {
                val w = size.width
                val h = size.height
                val cornerLen = 28.dp.toPx()
                val cornerPadding = 18.dp.toPx()
                val bracketStroke = 3.5.dp.toPx()
                val accentOrange = Color(0xFFFF9800)
                val goldAmber = Color(0xFFFFB300)

                // ── A. Corner Brackets ──
                // Top-Left
                drawLine(
                    color = accentOrange,
                    start = Offset(cornerPadding, cornerPadding),
                    end = Offset(cornerPadding + cornerLen, cornerPadding),
                    strokeWidth = bracketStroke,
                    cap = StrokeCap.Round,
                )
                drawLine(
                    color = accentOrange,
                    start = Offset(cornerPadding, cornerPadding),
                    end = Offset(cornerPadding, cornerPadding + cornerLen),
                    strokeWidth = bracketStroke,
                    cap = StrokeCap.Round,
                )
                // Top-Right
                drawLine(
                    color = accentOrange,
                    start = Offset(w - cornerPadding, cornerPadding),
                    end = Offset(w - cornerPadding - cornerLen, cornerPadding),
                    strokeWidth = bracketStroke,
                    cap = StrokeCap.Round,
                )
                drawLine(
                    color = accentOrange,
                    start = Offset(w - cornerPadding, cornerPadding),
                    end = Offset(w - cornerPadding, cornerPadding + cornerLen),
                    strokeWidth = bracketStroke,
                    cap = StrokeCap.Round,
                )
                // Bottom-Left
                drawLine(
                    color = accentOrange,
                    start = Offset(cornerPadding, h - cornerPadding),
                    end = Offset(cornerPadding + cornerLen, h - cornerPadding),
                    strokeWidth = bracketStroke,
                    cap = StrokeCap.Round,
                )
                drawLine(
                    color = accentOrange,
                    start = Offset(cornerPadding, h - cornerPadding),
                    end = Offset(cornerPadding, h - cornerPadding - cornerLen),
                    strokeWidth = bracketStroke,
                    cap = StrokeCap.Round,
                )
                // Bottom-Right
                drawLine(
                    color = accentOrange,
                    start = Offset(w - cornerPadding, h - cornerPadding),
                    end = Offset(w - cornerPadding - cornerLen, h - cornerPadding),
                    strokeWidth = bracketStroke,
                    cap = StrokeCap.Round,
                )
                drawLine(
                    color = accentOrange,
                    start = Offset(w - cornerPadding, h - cornerPadding),
                    end = Offset(w - cornerPadding, h - cornerPadding - cornerLen),
                    strokeWidth = bracketStroke,
                    cap = StrokeCap.Round,
                )

                // ── B. Inner Dashed Rounded Hand Guide ──
                val guideInsetX = 38.dp.toPx()
                val guideInsetY = 42.dp.toPx()
                val guideWidth = w - guideInsetX * 2
                val guideHeight = h - guideInsetY * 2
                val dashEffect = PathEffect.dashPathEffect(floatArrayOf(12f, 10f), 0f)

                drawRoundRect(
                    color = accentOrange.copy(alpha = 0.85f),
                    topLeft = Offset(guideInsetX, guideInsetY),
                    size = Size(guideWidth, guideHeight),
                    cornerRadius = CornerRadius(26.dp.toPx(), 26.dp.toPx()),
                    style = Stroke(width = 2.dp.toPx(), pathEffect = dashEffect),
                )

                // ── C. (Removed square reticle; replaced by centered camera logo below) ──

                // ── D. Animated Horizontal Laser Scanning Line ──
                if (scanLineActive) {
                    val currentY = h * scanProgress
                    val beamHeight = 48.dp.toPx()

                    // Vertical trailing glow
                    drawRect(
                        brush = Brush.verticalGradient(
                            colors = listOf(
                                Color.Transparent,
                                accentOrange.copy(alpha = 0.08f),
                                Color(0xFFD35400).copy(alpha = 0.35f),
                                accentOrange.copy(alpha = 0.08f),
                                Color.Transparent,
                            ),
                            startY = currentY - beamHeight / 2f,
                            endY = currentY + beamHeight / 2f,
                        ),
                        topLeft = Offset(guideInsetX - 8.dp.toPx(), currentY - beamHeight / 2f),
                        size = Size(guideWidth + 16.dp.toPx(), beamHeight),
                    )

                    // Crisp horizontal laser beam
                    drawLine(
                        brush = Brush.horizontalGradient(
                            colors = listOf(
                                Color.Transparent,
                                Color(0xFFD35400).copy(alpha = 0.75f),
                                accentOrange,
                                Color(0xFFFFF176),
                                accentOrange,
                                Color(0xFFD35400).copy(alpha = 0.75f),
                                Color.Transparent,
                            ),
                            startX = guideInsetX - 12.dp.toPx(),
                            endX = guideInsetX + guideWidth + 12.dp.toPx(),
                        ),
                        start = Offset(guideInsetX - 12.dp.toPx(), currentY),
                        end = Offset(guideInsetX + guideWidth + 12.dp.toPx(), currentY),
                        strokeWidth = 3.dp.toPx(),
                        cap = StrokeCap.Round,
                    )
                }
            }

            // ── 3.5. Center Camera Logo Badge (replaces square reticle) ──
            if (!isComplete) {
                Box(
                    modifier = Modifier
                        .align(Alignment.Center)
                        .size(54.dp)
                        .background(
                            color = Color(0xFFFFF8E7).copy(alpha = 0.92f),
                            shape = RoundedCornerShape(16.dp),
                        )
                        .border(
                            border = BorderStroke(1.5.dp, Color(0xFFFFB300).copy(alpha = pulseAlpha)),
                            shape = RoundedCornerShape(16.dp),
                        ),
                    contentAlignment = Alignment.Center,
                ) {
                    Icon(
                        imageVector = Icons.Outlined.PhotoCamera,
                        contentDescription = "Camera Target",
                        tint = SacredMaroon,
                        modifier = Modifier.size(28.dp),
                    )
                }
            }

            // ── 4. Floating Top "Scanning..." Pill Badge (Matching Image 1) ──
            Box(
                modifier = Modifier
                    .align(Alignment.TopCenter)
                    .padding(top = 16.dp)
            ) {
                Surface(
                    shape = RoundedCornerShape(50),
                    color = Color(0xFFFFF8E7).copy(alpha = 0.95f),
                    border = BorderStroke(1.dp, Color(0xFFFFD54F).copy(alpha = 0.85f)),
                    shadowElevation = 3.dp,
                ) {
                    Row(
                        modifier = Modifier.padding(horizontal = 14.dp, vertical = 6.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(8.dp),
                    ) {
                        Box(
                            modifier = Modifier
                                .size(8.dp)
                                .background(
                                    color = if (isComplete) Color(0xFF4CAF50)
                                            else Color(0xFFFFA000).copy(alpha = pulseAlpha),
                                    shape = CircleShape,
                                )
                        )
                        Text(
                            text = when {
                                isScanning -> "Scanning…"
                                pickedUri != null && !isComplete -> "Reading palm lines…"
                                isComplete -> "Scan complete ✓"
                                else -> "Scanning…"
                            },
                            style = MaterialTheme.typography.labelMedium.copy(
                                fontWeight = FontWeight.SemiBold,
                                color = SacredMaroon,
                            ),
                        )
                    }
                }
            }
        }
    }
}

@Composable
private fun PalmFeaturesCard(
    features: com.example.antardrishti.data.remote.dto.PalmFeatures?,
    onNavigateToConsult: (() -> Unit)? = null,
) {
    if (features == null) {
        Text("No features could be read.", style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
        return
    }

    Column(verticalArrangement = Arrangement.spacedBy(16.dp)) {
        // ── 1. Bhavishyavani (भविष्यवाणी) reading narrative — manuscript treatment ──
        if (!features.bhavishyavani.isNullOrBlank() && features.bhavishyavani != "null") {
            VedicCard {
                Column(Modifier.padding(18.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text(
                        "Palm Bhavishyavani (हस्तरेखा फल)",
                        style = MaterialTheme.typography.titleLarge,
                        color = SacredMaroon,
                    )
                    HorizontalDivider(color = MarigoldGold.copy(alpha = 0.5f))
                    Text(
                        features.bhavishyavani,
                        style = MaterialTheme.typography.bodyMedium,
                        lineHeight = 22.sp,
                        color = MaterialTheme.colorScheme.onSurface,
                    )
                }
            }
        }

        // ── 2. Observed palm lines ──
        Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
            SectionHeader("Observed Palm Lines")
            VedicCard {
                Column(Modifier.padding(horizontal = 18.dp, vertical = 8.dp)) {
                    features.heart_line?.let { if (it != "null") lineRow("Heart Line", it, Icons.Outlined.FavoriteBorder) }
                    features.head_line?.let { if (it != "null") lineRow("Head Line", it, Icons.Outlined.Psychology) }
                    features.life_line?.let { if (it != "null") lineRow("Life Line", it, Icons.Outlined.Timeline) }
                    features.fate_line?.let { if (it != "null") lineRow("Fate Line", it, Icons.Outlined.AutoGraph) }
                    features.overall_impression?.let {
                        if (it != "null") {
                            Text(
                                "Overall Impression",
                                style = MaterialTheme.typography.labelLarge,
                                color = SacredMaroon,
                                modifier = Modifier.padding(top = 8.dp),
                            )
                            Text(
                                it,
                                style = MaterialTheme.typography.bodyMedium,
                                color = MaterialTheme.colorScheme.onSurface,
                                modifier = Modifier.padding(bottom = 10.dp, top = 2.dp),
                            )
                        }
                    }
                }
            }
        }

        // ── 3. Next step: full astrological consultation ──
        if (onNavigateToConsult != null) {
            VedicPrimaryButton(
                onClick = onNavigateToConsult,
                modifier = Modifier.fillMaxWidth().height(52.dp),
            ) {
                Text("Get In-depth Kundli + Palm Reading", style = MaterialTheme.typography.labelLarge)
            }
        }
    }
}

@Composable
private fun lineRow(label: String, value: String, icon: ImageVector) {
    Row(
        modifier = Modifier.padding(vertical = 10.dp),
        verticalAlignment = Alignment.Top,
    ) {
        Icon(
            imageVector = icon,
            contentDescription = null,
            tint = SacredMaroon,
            modifier = Modifier.size(22.dp).padding(top = 1.dp),
        )
        Column(Modifier.padding(start = 14.dp)) {
            Text(label, style = MaterialTheme.typography.labelLarge, color = SacredMaroon)
            Text(value, style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
    }
}
