package com.example.antardrishti.ui.feature.consult

import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.ArrowDropDown
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FilterChip
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import com.example.antardrishti.data.remote.dto.ReadingTopic
import com.example.antardrishti.ui.UiState
import com.example.antardrishti.ui.components.EmptyState
import com.example.antardrishti.ui.components.ErrorState
import androidx.compose.runtime.LaunchedEffect
import org.koin.androidx.compose.koinViewModel

@OptIn(ExperimentalMaterial3Api::class, ExperimentalLayoutApi::class)
@Composable
fun ConsultScreen(
    onNavigateToKundli: (() -> Unit)? = null,
    vm: ConsultViewModel = koinViewModel(),
) {
    LaunchedEffect(Unit) { vm.loadProfiles() }
    val scroll = rememberScrollState()
    Column(
        modifier = Modifier.fillMaxSize().verticalScroll(scroll).padding(20.dp),
        verticalArrangement = Arrangement.spacedBy(16.dp),
    ) {
        Text("Consult", style = MaterialTheme.typography.headlineLarge, color = MaterialTheme.colorScheme.onBackground)
        Text("A personalised reading on a topic that matters.", style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)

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
                        Text(vm.selectedProfile?.label ?: "—", fontWeight = FontWeight.SemiBold, color = MaterialTheme.colorScheme.onSurface)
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

        // Topic chips
        FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            ReadingTopic.entries.forEach { t ->
                FilterChip(
                    selected = vm.topic == t,
                    onClick = { vm.selectTopic(t) },
                    label = { Text(t.key.replaceFirstChar { it.uppercase() }) },
                )
            }
        }

        Button(
            onClick = vm::requestReading,
            enabled = vm.selectedProfile != null,
            shape = RoundedCornerShape(12.dp),
            modifier = Modifier.fillMaxWidth().height(52.dp),
        ) { Text("Request reading") }

        when (val s = vm.state) {
            is UiState.Empty -> EmptyState(s.message)
            is UiState.Working -> Text(s.message, style = MaterialTheme.typography.bodyLarge, color = MaterialTheme.colorScheme.onSurfaceVariant)
            is UiState.Error -> ErrorState(s.message, vm::requestReading, retryLabel = if (vm.showUpsell) "Dismiss" else "Try again")
            is UiState.Success -> Card(
                shape = RoundedCornerShape(16.dp),
                colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surfaceVariant),
                modifier = Modifier.fillMaxWidth(),
            ) {
                Column(Modifier.padding(20.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    Text(s.data.topic.key.replaceFirstChar { it.uppercase() } + " reading", style = MaterialTheme.typography.titleMedium, color = MaterialTheme.colorScheme.onSurface)
                    Text(s.data.generated_text ?: "", style = MaterialTheme.typography.bodyLarge, color = MaterialTheme.colorScheme.onSurface)
                }
            }
            else -> {}
        }

        if (vm.showUpsell) UpsellCard(vm)
    }
}

@Composable
private fun UpsellCard(vm: ConsultViewModel) {
    Card(
        shape = RoundedCornerShape(16.dp),
        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
        modifier = Modifier.fillMaxWidth(),
    ) {
        Column(Modifier.padding(20.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Text("Unlock readings", style = MaterialTheme.typography.titleMedium, color = MaterialTheme.colorScheme.onSurface)
            Text("Readings need a day pass, credits, or a subscription.", style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedButton(onClick = vm::buyDayPass, shape = RoundedCornerShape(12.dp), modifier = Modifier.weight(1f)) { Text("Day pass") }
                OutlinedButton(onClick = vm::buyCredits, shape = RoundedCornerShape(12.dp), modifier = Modifier.weight(1f)) { Text("Credits") }
            }
            OutlinedButton(onClick = vm::buySubscription, shape = RoundedCornerShape(12.dp), modifier = Modifier.fillMaxWidth()) { Text("Subscribe") }
            vm.payMessage?.let { Text(it, style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant) }
        }
    }
}