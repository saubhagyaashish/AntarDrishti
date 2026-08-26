package com.example.antardrishti.ui.feature.home

import androidx.compose.foundation.BorderStroke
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
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.outlined.KeyboardArrowRight
import androidx.compose.material.icons.outlined.AutoGraph
import androidx.compose.material.icons.outlined.BackHand
import androidx.compose.material.icons.outlined.CalendarMonth
import androidx.compose.material.icons.outlined.Forum
import androidx.compose.material.icons.outlined.KeyboardArrowDown
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import com.example.antardrishti.data.remote.dto.ReadingTopic
import com.example.antardrishti.ui.UiState
import com.example.antardrishti.ui.components.AvatarPlaceholder
import com.example.antardrishti.ui.components.ErrorState
import com.example.antardrishti.ui.components.LoadingBox
import com.example.antardrishti.ui.components.ScreenBackground
import com.example.antardrishti.ui.components.SectionHeader
import com.example.antardrishti.ui.components.VedicCard
import com.example.antardrishti.ui.components.VedicChip
import com.example.antardrishti.ui.components.VedicDropdownSelector
import com.example.antardrishti.ui.navigation.Routes
import com.example.antardrishti.ui.theme.MarigoldGold
import com.example.antardrishti.ui.theme.SacredMaroon
import com.example.antardrishti.ui.util.RASHI_NAMES
import org.koin.androidx.compose.koinViewModel

@OptIn(ExperimentalMaterial3Api::class, ExperimentalLayoutApi::class)
@Composable
fun HomeScreen(
    onNavigate: (String) -> Unit,
    vm: HomeViewModel = koinViewModel(),
) {
    val scroll = rememberScrollState()
    ScreenBackground {
        Column(
            modifier = Modifier.fillMaxSize().verticalScroll(scroll).padding(horizontal = 24.dp, vertical = 16.dp),
            verticalArrangement = Arrangement.spacedBy(16.dp),
        ) {
            // Header — Antar Drishti & Daily Horoscope
            Row(
                modifier = Modifier.fillMaxWidth().padding(vertical = 4.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                AvatarPlaceholder(size = 46.dp)
                Column(
                    modifier = Modifier.padding(start = 14.dp).weight(1f),
                ) {
                    Text(
                        "Antar Drishti",
                        style = MaterialTheme.typography.headlineMedium,
                        color = SacredMaroon,
                        fontWeight = FontWeight.Bold,
                    )
                    Text(
                        "Daily Horoscope",
                        style = MaterialTheme.typography.bodyMedium,
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                    )
                }
            }

            // 1. Topic options spaced out to match the full width of below options
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(8.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                ReadingTopic.entries.forEach { t ->
                    VedicChip(
                        label = t.key.replaceFirstChar { it.uppercase() },
                        selected = vm.topic == t,
                        onClick = { vm.chooseTopic(t) },
                        modifier = Modifier.weight(1f),
                    )
                }
            }

            // 2. Sign picker using VedicDropdownSelector
            VedicDropdownSelector(
                label = "Sign: ",
                selectedText = RASHI_NAMES[vm.sign],
                options = RASHI_NAMES,
                selectedIndex = vm.sign,
                onOptionSelected = vm::chooseSign,
            )

            // Horoscope teaser — Stitch "horoscope card"
            when (val s = vm.state) {
                is UiState.Loading -> Box(Modifier.fillMaxWidth().height(160.dp)) { LoadingBox() }
                is UiState.Error -> ErrorState(s.message, vm::load)
                is UiState.Success -> VedicCard(modifier = Modifier.fillMaxWidth()) {
                    Column(Modifier.padding(20.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                        Text(
                            "${s.data.sign_name} Horoscope",
                            style = MaterialTheme.typography.titleLarge,
                            color = SacredMaroon,
                        )
                        Text(
                            "For Today",
                            style = MaterialTheme.typography.labelLarge,
                            color = MaterialTheme.colorScheme.onSurfaceVariant,
                        )
                        HorizontalDivider(color = MarigoldGold.copy(alpha = 0.5f))
                        Text(s.data.content, style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurface)
                    }
                }
                else -> {}
            }

            Spacer(Modifier.height(8.dp))
            SectionHeader("Astrological Services")
            serviceCard("Create Kundli", "Generate detailed birth charts", Icons.Outlined.AutoGraph, Routes.KUNDLI, onNavigate)
            serviceCard("Palm Reading", "Analyze life lines and future", Icons.Outlined.BackHand, Routes.PALMISTRY, onNavigate)
            serviceCard("Consult", "Get a personalised reading on a topic that matters", Icons.Outlined.Forum, Routes.CONSULT, onNavigate)
        }
    }
}

@Composable
private fun serviceCard(
    title: String,
    subtitle: String,
    icon: ImageVector,
    route: String,
    onNavigate: (String) -> Unit,
) {
    VedicCard(modifier = Modifier.fillMaxWidth(), onClick = { onNavigate(route) }) {
        Row(
            modifier = Modifier.padding(horizontal = 18.dp, vertical = 16.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Icon(
                imageVector = icon,
                contentDescription = null,
                tint = SacredMaroon,
                modifier = Modifier.size(28.dp),
            )
            Column(Modifier.padding(start = 14.dp).weight(1f)) {
                Text(title, style = MaterialTheme.typography.titleLarge, color = MaterialTheme.colorScheme.onSurface)
                Text(subtitle, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
            Icon(
                Icons.AutoMirrored.Outlined.KeyboardArrowRight,
                contentDescription = null,
                tint = MarigoldGold,
            )
        }
    }
}
