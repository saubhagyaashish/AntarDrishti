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
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import com.example.antardrishti.data.remote.dto.BirthProfileResponse
import com.example.antardrishti.ui.UiState
import com.example.antardrishti.ui.components.EmptyState
import com.example.antardrishti.ui.components.ErrorState
import com.example.antardrishti.ui.components.LoadingBox
import com.example.antardrishti.ui.util.RASHI_NAMES
import org.koin.androidx.compose.koinViewModel

@Composable
fun KundliScreen(
    onOpenChart: (String) -> Unit,
    onOpenOcr: () -> Unit,
    vm: KundliViewModel = koinViewModel(),
) {
    Column(Modifier.fillMaxSize().padding(20.dp), verticalArrangement = Arrangement.spacedBy(16.dp)) {
        Text("Kundli", style = MaterialTheme.typography.headlineLarge, color = MaterialTheme.colorScheme.onBackground)
        Text("Birth charts for you and your family.", style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)

        Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            OutlinedButton(onClick = vm::openCreate, shape = RoundedCornerShape(12.dp)) { Text("New profile") }
            OutlinedButton(onClick = onOpenOcr, shape = RoundedCornerShape(12.dp)) { Text("Scan kundli") }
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

    if (vm.showCreate) CreateProfileDialog(vm)
}

@Composable
private fun ProfileRow(profile: BirthProfileResponse, onClick: () -> Unit) {
    Card(
        shape = RoundedCornerShape(16.dp),
        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
        modifier = Modifier.fillMaxWidth().clickable(onClick = onClick),
    ) {
        Column(Modifier.padding(18.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
            Row(verticalAlignment = androidx.compose.ui.Alignment.CenterVertically) {
                Text(profile.label, style = MaterialTheme.typography.titleMedium, color = MaterialTheme.colorScheme.onSurface)
                profile.chart_summary?.let {
                    val asc = RASHI_NAMES.getOrNull(it.ascendant_sign)
                    if (asc != null) Text("  · Asc $asc", style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
                }
            }
            Text(
                "Born ${profile.birth_date} at ${profile.birth_time}, ${profile.birth_place_text}",
                style = MaterialTheme.typography.bodyMedium,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
            Text("Open chart", fontWeight = FontWeight.Medium, color = MaterialTheme.colorScheme.primary, style = MaterialTheme.typography.labelLarge)
        }
    }
}

@Composable
private fun CreateProfileDialog(vm: KundliViewModel) {
    AlertDialog(
        onDismissRequest = vm::cancelCreate,
        title = { Text("New birth profile") },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                OutlinedTextField(value = vm.label, onValueChange = vm::onLabel, label = { Text("Label (e.g. Self)") }, singleLine = true)
                OutlinedTextField(value = vm.birthDate, onValueChange = vm::onBirthDate, label = { Text("Birth date (YYYY-MM-DD)") }, singleLine = true)
                OutlinedTextField(value = vm.birthTime, onValueChange = vm::onBirthTime, label = { Text("Birth time (HH:MM, 24h)") }, singleLine = true)
                OutlinedTextField(value = vm.birthPlace, onValueChange = vm::onBirthPlace, label = { Text("Birth place") }, singleLine = true)
                vm.formError?.let { Text(it, color = MaterialTheme.colorScheme.error, style = MaterialTheme.typography.bodyMedium) }
            }
        },
        confirmButton = { TextButton(onClick = vm::create, enabled = !vm.creating) { Text(if (vm.creating) "Saving…" else "Save") } },
        dismissButton = { TextButton(onClick = vm::cancelCreate) { Text("Cancel") } },
    )
}