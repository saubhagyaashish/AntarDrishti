package com.example.antardrishti.ui.feature.consult

import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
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
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.AutoAwesome
import androidx.compose.material.icons.outlined.KeyboardArrowDown
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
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
import com.example.antardrishti.ui.components.ScreenBackground
import com.example.antardrishti.ui.components.VedicCard
import com.example.antardrishti.ui.components.VedicChip
import com.example.antardrishti.ui.components.VedicDropdownSelector
import com.example.antardrishti.ui.components.VedicPrimaryButton
import com.example.antardrishti.ui.components.VedicSecondaryButton
import com.example.antardrishti.ui.theme.MarigoldGold
import com.example.antardrishti.ui.theme.SacredMaroon
import org.koin.androidx.compose.koinViewModel

@OptIn(ExperimentalMaterial3Api::class, ExperimentalLayoutApi::class)
@Composable
fun ConsultScreen(
    onNavigateToKundli: (() -> Unit)? = null,
    vm: ConsultViewModel = koinViewModel(),
) {
    LaunchedEffect(Unit) { vm.loadProfiles() }
    val scroll = rememberScrollState()
    ScreenBackground {
        Column(
            modifier = Modifier.fillMaxSize().verticalScroll(scroll).padding(horizontal = 24.dp, vertical = 16.dp),
            verticalArrangement = Arrangement.spacedBy(16.dp),
        ) {
            Text(
                "Consult AI Astrologer",
                style = MaterialTheme.typography.headlineLarge,
                color = SacredMaroon,
                modifier = Modifier.padding(top = 8.dp),
            )
            Text(
                "Ask AI Vedic expert for guidance on your life's journey.",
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

            // Topic chips spaced out to match the full width of above and below options
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(8.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                ReadingTopic.entries.forEach { t ->
                    VedicChip(
                        label = t.key.replaceFirstChar { it.uppercase() },
                        selected = vm.topic == t,
                        onClick = { vm.selectTopic(t) },
                        modifier = Modifier.weight(1f),
                    )
                }
            }

            VedicPrimaryButton(
                onClick = vm::requestReading,
                enabled = vm.selectedProfile != null,
                modifier = Modifier.fillMaxWidth().height(52.dp),
            ) { Text("Request reading", style = MaterialTheme.typography.labelLarge) }

            when (val s = vm.state) {
                is UiState.Empty -> EmptyState(s.message)
                is UiState.Working -> Text(s.message, style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
                is UiState.Error -> ErrorState(s.message, vm::requestReading, retryLabel = if (vm.showUpsell) "Dismiss" else "Try again")
                is UiState.Success -> VedicCard(modifier = Modifier.fillMaxWidth()) {
                    Column(Modifier.padding(20.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            Icon(Icons.Outlined.AutoAwesome, contentDescription = null, tint = SacredMaroon)
                            Text(
                                s.data.topic.key.replaceFirstChar { it.uppercase() } + " reading",
                                style = MaterialTheme.typography.titleLarge,
                                color = SacredMaroon,
                                modifier = Modifier.padding(start = 10.dp),
                            )
                        }
                        HorizontalDivider(color = MarigoldGold.copy(alpha = 0.5f))
                        Text(s.data.generated_text ?: "", style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurface)
                    }
                }
                else -> {}
            }

            if (vm.showUpsell) UpsellCard(vm)
        }
    }
}

@Composable
private fun UpsellCard(vm: ConsultViewModel) {
    VedicCard(
        modifier = Modifier.fillMaxWidth(),
        colors = androidx.compose.material3.CardDefaults.cardColors(
            containerColor = MaterialTheme.colorScheme.surfaceVariant,
            contentColor = MaterialTheme.colorScheme.onSurface,
        ),
    ) {
        Column(Modifier.padding(20.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Text("Unlock readings", style = MaterialTheme.typography.titleLarge, color = SacredMaroon)
            Text(
                "Readings need a day pass, credits, or a subscription.",
                style = MaterialTheme.typography.bodyMedium,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
            HorizontalDivider(color = MarigoldGold.copy(alpha = 0.5f))
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                VedicSecondaryButton(onClick = vm::buyDayPass, modifier = Modifier.weight(1f)) { Text("Day pass") }
                VedicSecondaryButton(onClick = vm::buyCredits, modifier = Modifier.weight(1f)) { Text("Credits") }
            }
            VedicSecondaryButton(onClick = vm::buySubscription, modifier = Modifier.fillMaxWidth()) { Text("Subscribe") }
            vm.payMessage?.let { Text(it, style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant) }
        }
    }
}
