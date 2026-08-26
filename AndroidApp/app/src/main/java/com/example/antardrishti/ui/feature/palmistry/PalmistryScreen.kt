package com.example.antardrishti.ui.feature.palmistry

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
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.ArrowDropDown
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import coil3.compose.AsyncImage
import com.example.antardrishti.ui.UiState
import com.example.antardrishti.ui.components.EmptyState
import com.example.antardrishti.ui.components.ErrorState
import com.example.antardrishti.ui.components.PhotoPicker
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.runtime.LaunchedEffect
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
    PhotoPicker(trigger) { uri -> trigger = false; vm.analyse(uri) }

    Column(
        modifier = Modifier.fillMaxSize().verticalScroll(scroll).padding(20.dp),
        verticalArrangement = Arrangement.spacedBy(16.dp),
    ) {
        Text("Palmistry", style = MaterialTheme.typography.headlineLarge, color = MaterialTheme.colorScheme.onBackground)
        Text("Photograph a palm to read the major lines and life indications.", style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)

        // Profile selector
        var menu by remember { mutableStateOf(false) }
        when (val ps = vm.profilesState) {
            is UiState.Success -> {
                Box {
                    Row(
                        modifier = Modifier.fillMaxWidth().clickable { menu = true }.padding(vertical = 8.dp),
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        Text("Profile: ", style = MaterialTheme.typography.bodyLarge, color = MaterialTheme.colorScheme.onSurfaceVariant)
                        Text(vm.selectedProfile?.label ?: "—", fontWeight = androidx.compose.ui.text.font.FontWeight.SemiBold, color = MaterialTheme.colorScheme.onSurface)
                        Spacer(Modifier.fillMaxWidth(0.9f))
                        Icon(Icons.Filled.ArrowDropDown, contentDescription = "Pick profile")
                    }
                    DropdownMenu(expanded = menu, onDismissRequest = { menu = false }) {
                        ps.data.forEach { p ->
                            DropdownMenuItem(text = { Text(p.label) }, onClick = { vm.selectProfile(p); menu = false })
                        }
                    }
                }
            }
            is UiState.Empty -> EmptyState(
                message = ps.message,
                actionLabel = if (onNavigateToKundli != null) "Add birth profile" else "Refresh",
                onAction = onNavigateToKundli ?: vm::loadProfiles,
            )
            is UiState.Error -> ErrorState(ps.message, vm::loadProfiles)
            else -> {}
        }

        Button(
            onClick = { trigger = true },
            enabled = vm.selectedProfile != null,
            shape = RoundedCornerShape(12.dp),
            modifier = Modifier.fillMaxWidth().height(52.dp),
        ) { Text("Pick a palm photo") }

        vm.pickedUri?.let { uri ->
            Card(shape = RoundedCornerShape(16.dp), colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface)) {
                AsyncImage(
                    model = uri,
                    contentDescription = "Selected palm",
                    contentScale = ContentScale.Fit,
                    modifier = Modifier.fillMaxWidth().height(220.dp),
                )
            }
        }

        when (val s = vm.state) {
            is UiState.Empty -> EmptyState(s.message)
            is UiState.Working -> Text(s.message, style = MaterialTheme.typography.bodyLarge, color = MaterialTheme.colorScheme.onSurfaceVariant)
            is UiState.Error -> ErrorState(s.message, onRetry = { trigger = true })
            is UiState.Success -> PalmFeaturesCard(
                features = s.data.extracted_features,
                onNavigateToConsult = onNavigateToConsult,
            )
            else -> {}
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
        // ── 1. Bhavishyavani (भविष्यवाणी) Reading Narrative ──
        if (!features.bhavishyavani.isNullOrBlank() && features.bhavishyavani != "null") {
            Card(
                shape = RoundedCornerShape(16.dp),
                colors = CardDefaults.cardColors(
                    containerColor = MaterialTheme.colorScheme.primaryContainer.copy(alpha = 0.35f),
                ),
            ) {
                Column(Modifier.padding(18.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Text(
                            "Palm Bhavishyavani (हस्तरेखा फल)",
                            style = MaterialTheme.typography.titleMedium,
                            fontWeight = androidx.compose.ui.text.font.FontWeight.Bold,
                            color = MaterialTheme.colorScheme.primary,
                        )
                    }
                    Text(
                        features.bhavishyavani,
                        style = MaterialTheme.typography.bodyMedium,
                        lineHeight = 22.sp,
                        color = MaterialTheme.colorScheme.onSurface,
                    )
                }
            }
        }

        // ── 2. Extracted Palm Lines & Physical Features ──
        Card(
            shape = RoundedCornerShape(16.dp),
            colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surfaceVariant),
        ) {
            Column(Modifier.padding(18.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                Text(
                    "Observed Palm Lines",
                    style = MaterialTheme.typography.titleMedium,
                    fontWeight = androidx.compose.ui.text.font.FontWeight.SemiBold,
                    color = MaterialTheme.colorScheme.onSurface,
                )
                features.heart_line?.let { if (it != "null") lineRow("Heart line", it) }
                features.head_line?.let { if (it != "null") lineRow("Head line", it) }
                features.life_line?.let { if (it != "null") lineRow("Life line", it) }
                features.fate_line?.let { if (it != "null") lineRow("Fate line", it) }
                features.overall_impression?.let {
                    if (it != "null") {
                        Text(
                            "Overall Impression",
                            style = MaterialTheme.typography.labelLarge,
                            color = MaterialTheme.colorScheme.primary,
                            modifier = Modifier.padding(top = 4.dp),
                        )
                        Text(it, style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurface)
                    }
                }
            }
        }

        // ── 3. Next Step: Full Astrological Consultation ──
        if (onNavigateToConsult != null) {
            Button(
                onClick = onNavigateToConsult,
                shape = RoundedCornerShape(12.dp),
                modifier = Modifier.fillMaxWidth().height(52.dp),
            ) {
                Text("Get In-depth Kundli + Palm Reading")
            }
        }
    }
}

@Composable
private fun lineRow(label: String, value: String) {
    Column {
        Text(label, style = MaterialTheme.typography.labelLarge, color = MaterialTheme.colorScheme.primary)
        Text(value, style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurface)
    }
}