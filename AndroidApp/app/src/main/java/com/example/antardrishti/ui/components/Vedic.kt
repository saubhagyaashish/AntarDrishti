package com.example.antardrishti.ui.components

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxScope
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Card
import androidx.compose.material3.CardColors
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.ExposedDropdownMenuBox
import androidx.compose.material3.ExposedDropdownMenuDefaults
import androidx.compose.material3.FilterChip
import androidx.compose.material3.FilterChipDefaults
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextField
import androidx.compose.material3.TextFieldDefaults
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.Person
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.rotate
import androidx.compose.ui.draw.shadow
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.VisualTransformation
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import com.example.antardrishti.R
import com.example.antardrishti.ui.theme.ChipFill
import com.example.antardrishti.ui.theme.DeepSaffron
import com.example.antardrishti.ui.theme.MarigoldGold
import com.example.antardrishti.ui.theme.Primary
import com.example.antardrishti.ui.theme.SacredMaroon
import com.example.antardrishti.ui.theme.WarmShadow

// ── Vedic Harmony shared components ──────────────────────────────────────────
// Purely presentational wrappers around M3 components encoding the Stitch
// design language: gold-bordered cream cards, saffron primary actions,
// bottom-border-only inputs, diamond motifs and mandala watermarks.

/**
 * Screen root: paints the cream background and a faint mandala watermark
 * (3–5% opacity per the design system) behind the scrolled content.
 */
@Composable
fun ScreenBackground(
    modifier: Modifier = Modifier,
    watermark: Boolean = true,
    content: @Composable BoxScope.() -> Unit,
) {
    Box(modifier.fillMaxSize().background(MaterialTheme.colorScheme.background)) {
        if (watermark) {
            Image(
                painter = painterResource(R.drawable.ic_mandala),
                contentDescription = null,
                modifier = Modifier
                    .align(Alignment.Center)
                    .size(320.dp)
                    .alpha(0.05f),
                colorFilter = androidx.compose.ui.graphics.ColorFilter.tint(SacredMaroon),
            )
        }
        content()
    }
}

/** Mandala watermark for targeted use (e.g. behind a hero area). */
@Composable
fun MandalaWatermark(modifier: Modifier = Modifier, alpha: Float = 0.04f) {
    Image(
        painter = painterResource(R.drawable.ic_mandala),
        contentDescription = null,
        modifier = modifier.alpha(alpha),
        colorFilter = androidx.compose.ui.graphics.ColorFilter.tint(SacredMaroon),
    )
}

/**
 * Core container: cream tonal surface, 8dp corners, 1px Marigold Gold border
 * and a whisper of warm (maroon) shadow — "tonal layers and gold outlines".
 */
@Composable
fun VedicCard(
    modifier: Modifier = Modifier,
    onClick: (() -> Unit)? = null,
    colors: CardColors = CardDefaults.cardColors(
        containerColor = MaterialTheme.colorScheme.surface,
        contentColor = MaterialTheme.colorScheme.onSurface,
    ),
    content: @Composable () -> Unit,
) {
    val shape = MaterialTheme.shapes.medium
    val cardModifier = modifier
        .shadow(elevation = 2.dp, shape = shape, spotColor = WarmShadow, ambientColor = WarmShadow)
        .border(BorderStroke(1.dp, MarigoldGold), shape)
    if (onClick != null) {
        Card(onClick = onClick, modifier = cardModifier, shape = shape, colors = colors) { content() }
    } else {
        Card(modifier = cardModifier, shape = shape, colors = colors) { content() }
    }
}

/** Primary action: solid Deep Saffron, cream/white label, softened rectangle. */
@Composable
fun VedicPrimaryButton(
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    enabled: Boolean = true,
    content: @Composable () -> Unit,
) {
    Button(
        onClick = onClick,
        modifier = modifier,
        enabled = enabled,
        shape = RoundedCornerShape(4.dp),
        colors = ButtonDefaults.buttonColors(
            containerColor = DeepSaffron,
            contentColor = Color.White,
            disabledContainerColor = DeepSaffron.copy(alpha = 0.4f),
            disabledContentColor = Color.White.copy(alpha = 0.7f),
        ),
    ) { content() }
}

/** Secondary action: 1px Marigold Gold border, saffron-brown label. */
@Composable
fun VedicSecondaryButton(
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    enabled: Boolean = true,
    content: @Composable () -> Unit,
) {
    OutlinedButton(
        onClick = onClick,
        modifier = modifier,
        enabled = enabled,
        shape = RoundedCornerShape(4.dp),
        border = BorderStroke(1.dp, MarigoldGold),
        colors = ButtonDefaults.outlinedButtonColors(
            containerColor = Color.Transparent,
            contentColor = Primary,
        ),
    ) { content() }
}

/**
 * Section heading in Playfair with the kundli-diamond motif: a small 45°
 * rotated square with a gold stroke, and an optional trailing hairline.
 */
@Composable
fun SectionHeader(
    text: String,
    modifier: Modifier = Modifier,
    trailingLine: Boolean = true,
) {
    Row(
        modifier = modifier.fillMaxWidth(),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Box(
            Modifier
                .size(9.dp)
                .rotate(45f)
                .border(1.dp, MarigoldGold, RoundedCornerShape(1.dp))
        )
        Spacer(Modifier.width(10.dp))
        Text(
            text = text,
            style = MaterialTheme.typography.headlineMedium,
            color = SacredMaroon,
        )
        if (trailingLine) {
            Spacer(Modifier.width(16.dp))
            HorizontalDivider(
                modifier = Modifier.weight(1f),
                color = MaterialTheme.colorScheme.outlineVariant,
            )
        }
    }
}

/**
 * Input field in the design's voice: label above in Work Sans, the field itself
 * is a bottom-border-only line — focused in Sacred Maroon, resting hairline gold.
 */
@Composable
fun VedicTextField(
    value: String,
    onValueChange: (String) -> Unit,
    label: String,
    modifier: Modifier = Modifier,
    singleLine: Boolean = true,
    placeholder: String? = null,
    visualTransformation: VisualTransformation = VisualTransformation.None,
) {
    TextField(
        value = value,
        onValueChange = onValueChange,
        modifier = modifier.fillMaxWidth(),
        singleLine = singleLine,
        visualTransformation = visualTransformation,
        textStyle = MaterialTheme.typography.bodyMedium,
        label = { Text(label, style = MaterialTheme.typography.labelLarge) },
        placeholder = placeholder?.let { { Text(it, style = MaterialTheme.typography.bodyMedium) } },
        shape = RoundedCornerShape(4.dp),
        colors = TextFieldDefaults.colors(
            focusedContainerColor = Color.Transparent,
            unfocusedContainerColor = Color.Transparent,
            disabledContainerColor = Color.Transparent,
            focusedIndicatorColor = SacredMaroon,
            unfocusedIndicatorColor = MaterialTheme.colorScheme.outlineVariant,
            focusedLabelColor = SacredMaroon,
            unfocusedLabelColor = MaterialTheme.colorScheme.onSurfaceVariant,
            cursorColor = SacredMaroon,
        ),
    )
}

/** Tag/chip for doshas, gunas, topics: light saffron fill, deep saffron text. */
@Composable
fun VedicChip(
    label: String,
    selected: Boolean,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
) {
    FilterChip(
        selected = selected,
        onClick = onClick,
        modifier = modifier,
        shape = RoundedCornerShape(8.dp),
        border = FilterChipDefaults.filterChipBorder(
            enabled = true,
            selected = selected,
            borderColor = MarigoldGold,
            selectedBorderColor = DeepSaffron,
            borderWidth = 1.dp,
        ),
        colors = FilterChipDefaults.filterChipColors(
            containerColor = ChipFill,
            labelColor = Primary,
            selectedContainerColor = DeepSaffron,
            selectedLabelColor = Color.White,
        ),
        label = {
            Text(
                text = label,
                style = MaterialTheme.typography.labelMedium,
                textAlign = TextAlign.Center,
                modifier = Modifier.fillMaxWidth(),
                maxLines = 1,
            )
        },
    )
}

/**
 * App brand logo icon component using the sacred astrological palm mandala logo asset.
 */
@Composable
fun AppLogoIcon(
    modifier: Modifier = Modifier,
    size: Dp = 40.dp,
) {
    Image(
        painter = painterResource(R.drawable.ic_logo),
        contentDescription = "AntarDrishti Logo",
        contentScale = ContentScale.Crop,
        modifier = modifier
            .size(size)
            .clip(RoundedCornerShape(10.dp))
            .border(1.dp, MarigoldGold, RoundedCornerShape(10.dp)),
    )
}

/**
 * Avatar or Brand Logo component: renders the custom logo or user initial.
 */
@Composable
fun AvatarPlaceholder(
    modifier: Modifier = Modifier,
    initial: String? = null,
    size: Dp = 40.dp,
) {
    if (initial != null) {
        Box(
            modifier = modifier
                .size(size)
                .clip(CircleShape)
                .background(MaterialTheme.colorScheme.secondaryContainer)
                .border(1.dp, MarigoldGold, CircleShape),
            contentAlignment = Alignment.Center,
        ) {
            Text(
                text = initial.take(1).uppercase(),
                style = MaterialTheme.typography.titleLarge,
                fontWeight = FontWeight.SemiBold,
                color = SacredMaroon,
            )
        }
    } else {
        AppLogoIcon(modifier = modifier, size = size)
    }
}

/**
 * Custom dropdown selector matching the Vedic manuscript theme:
 * matches full selector button width, warm cream container, gold outline,
 * maroon text, and soft saffron item highlights.
 */
@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun VedicDropdownSelector(
    label: String,
    selectedText: String,
    options: List<String>,
    selectedIndex: Int,
    onOptionSelected: (Int) -> Unit,
    modifier: Modifier = Modifier,
) {
    var expanded by remember { mutableStateOf(false) }

    ExposedDropdownMenuBox(
        expanded = expanded,
        onExpandedChange = { expanded = !expanded },
        modifier = modifier.fillMaxWidth(),
    ) {
        Surface(
            shape = RoundedCornerShape(12.dp),
            color = MaterialTheme.colorScheme.surfaceVariant.copy(alpha = 0.55f),
            border = BorderStroke(1.dp, MarigoldGold.copy(alpha = 0.6f)),
            modifier = Modifier
                .fillMaxWidth()
                .menuAnchor(),
        ) {
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(horizontal = 14.dp, vertical = 12.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Text(
                    text = label,
                    style = MaterialTheme.typography.bodyMedium,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                )
                Text(
                    text = selectedText,
                    style = MaterialTheme.typography.titleMedium,
                    fontWeight = FontWeight.SemiBold,
                    color = SacredMaroon,
                )
                Spacer(Modifier.weight(1f))
                ExposedDropdownMenuDefaults.TrailingIcon(expanded = expanded)
            }
        }

        ExposedDropdownMenu(
            expanded = expanded,
            onDismissRequest = { expanded = false },
            modifier = Modifier
                .background(MaterialTheme.colorScheme.surface)
                .border(1.dp, MarigoldGold.copy(alpha = 0.7f), RoundedCornerShape(12.dp)),
            shape = RoundedCornerShape(12.dp),
        ) {
            options.forEachIndexed { index, option ->
                val isSelected = index == selectedIndex
                DropdownMenuItem(
                    text = {
                        Text(
                            text = option,
                            style = MaterialTheme.typography.bodyMedium,
                            fontWeight = if (isSelected) FontWeight.Bold else FontWeight.Medium,
                            color = if (isSelected) SacredMaroon else MaterialTheme.colorScheme.onSurface,
                        )
                    },
                    onClick = {
                        onOptionSelected(index)
                        expanded = false
                    },
                    contentPadding = ExposedDropdownMenuDefaults.ItemContentPadding,
                    modifier = Modifier
                        .fillMaxWidth()
                        .background(
                            if (isSelected) DeepSaffron.copy(alpha = 0.15f) else Color.Transparent
                        ),
                )
            }
        }
    }
}
