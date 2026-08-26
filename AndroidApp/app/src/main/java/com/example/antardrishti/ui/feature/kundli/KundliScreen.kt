package com.example.antardrishti.ui.feature.kundli

import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.outlined.KeyboardArrowRight
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import com.example.antardrishti.data.remote.dto.BirthProfileResponse
import com.example.antardrishti.ui.UiState
import com.example.antardrishti.ui.components.EmptyState
import com.example.antardrishti.ui.components.ErrorState
import com.example.antardrishti.ui.components.LoadingBox
import com.example.antardrishti.ui.components.ScreenBackground
import com.example.antardrishti.ui.components.VedicCard
import com.example.antardrishti.ui.components.VedicSecondaryButton
import com.example.antardrishti.ui.components.VedicTextField
import com.example.antardrishti.ui.theme.DeepSaffron
import com.example.antardrishti.ui.theme.MarigoldGold
import com.example.antardrishti.ui.theme.SacredMaroon
import com.example.antardrishti.ui.util.RASHI_NAMES
import org.koin.androidx.compose.koinViewModel

@Composable
fun KundliScreen(
    onOpenChart: (String) -> Unit,
    onOpenOcr: () -> Unit,
    vm: KundliViewModel = koinViewModel(),
) {
    ScreenBackground {
        Column(
            Modifier.fillMaxSize().padding(horizontal = 24.dp, vertical = 16.dp),
            verticalArrangement = Arrangement.spacedBy(16.dp),
        ) {
            Text("Generate Kundli", style = MaterialTheme.typography.headlineLarge, color = SacredMaroon, modifier = Modifier.padding(top = 8.dp))
            Text(
                "Enter your birth details accurately to cast your personalized Vedic birth chart.",
                style = MaterialTheme.typography.bodyMedium,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )

            Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                VedicSecondaryButton(onClick = vm::openCreate, modifier = Modifier.weight(1f)) { Text("New profile") }
                VedicSecondaryButton(onClick = onOpenOcr, modifier = Modifier.weight(1f)) { Text("Scan kundli") }
            }

            when (val s = vm.state) {
                is UiState.Loading -> LoadingBox()
                is UiState.Error -> ErrorState(s.message, vm::load)
                is UiState.Empty -> EmptyState(s.message, "Add profile", vm::openCreate)
                is UiState.Success -> LazyColumn(verticalArrangement = Arrangement.spacedBy(12.dp)) {
                    items(s.data, key = { it.id }) { profile ->
                        ProfileRow(profile) { onOpenChart(profile.id) }
                    }
                }
                else -> {}
            }
        }
    }

    if (vm.showCreate) CreateProfileDialog(vm)
}

@Composable
private fun ProfileRow(profile: BirthProfileResponse, onClick: () -> Unit) {
    VedicCard(modifier = Modifier.fillMaxWidth(), onClick = onClick) {
        Row(
            modifier = Modifier.padding(horizontal = 18.dp, vertical = 16.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Text(profile.label, style = MaterialTheme.typography.titleLarge, color = MaterialTheme.colorScheme.onSurface)
                    profile.chart_summary?.let {
                        val asc = RASHI_NAMES.getOrNull(it.ascendant_sign)
                        if (asc != null) Text(
                            "  · Asc $asc",
                            style = MaterialTheme.typography.labelLarge,
                            color = DeepSaffron,
                        )
                    }
                }
                Text(
                    "Born ${profile.birth_date} at ${profile.birth_time}, ${profile.birth_place_text}",
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                )
                Text(
                    "Open chart",
                    fontWeight = FontWeight.Medium,
                    color = SacredMaroon,
                    style = MaterialTheme.typography.labelLarge,
                )
            }
            Icon(
                Icons.AutoMirrored.Outlined.KeyboardArrowRight,
                contentDescription = null,
                tint = MarigoldGold,
            )
        }
    }
}

@Composable
private fun CreateProfileDialog(vm: KundliViewModel) {
    AlertDialog(
        onDismissRequest = vm::cancelCreate,
        containerColor = MaterialTheme.colorScheme.surface,
        title = {
            Text("New birth profile", style = MaterialTheme.typography.headlineMedium, color = SacredMaroon)
        },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                VedicTextField(value = vm.label, onValueChange = vm::onLabel, label = "Label (e.g. Self)")
                VedicTextField(value = vm.birthDate, onValueChange = vm::onBirthDate, label = "Date of Birth (YYYY-MM-DD)")
                VedicTextField(value = vm.birthTime, onValueChange = vm::onBirthTime, label = "Time of Birth (HH:MM, 24h)")
                VedicTextField(value = vm.birthPlace, onValueChange = vm::onBirthPlace, label = "Place of Birth")
                vm.formError?.let { Text(it, color = MaterialTheme.colorScheme.error, style = MaterialTheme.typography.bodyMedium) }
            }
        },
        confirmButton = {
            TextButton(onClick = vm::create, enabled = !vm.creating) {
                Text(if (vm.creating) "Saving…" else "Save", color = SacredMaroon, fontWeight = FontWeight.SemiBold)
            }
        },
        dismissButton = { TextButton(onClick = vm::cancelCreate) { Text("Cancel", color = MaterialTheme.colorScheme.onSurfaceVariant) } },
    )
}
