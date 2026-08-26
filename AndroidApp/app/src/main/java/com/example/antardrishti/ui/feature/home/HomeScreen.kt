package com.example.antardrishti.ui.feature.home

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
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FilterChip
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
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import com.example.antardrishti.data.remote.dto.ReadingTopic
import com.example.antardrishti.ui.UiState
import com.example.antardrishti.ui.components.ErrorState
import com.example.antardrishti.ui.components.LoadingBox
import com.example.antardrishti.ui.navigation.Routes
import com.example.antardrishti.ui.util.RASHI_NAMES
import org.koin.androidx.compose.koinViewModel

@OptIn(ExperimentalMaterial3Api::class, ExperimentalLayoutApi::class)
@Composable
fun HomeScreen(
    onNavigate: (String) -> Unit,
    vm: HomeViewModel = koinViewModel(),
) {
    val scroll = rememberScrollState()
    Column(
        modifier = Modifier.fillMaxSize().verticalScroll(scroll).padding(20.dp),
        verticalArrangement = Arrangement.spacedBy(16.dp),
    ) {
        Text("Today's reading", style = MaterialTheme.typography.headlineLarge, color = MaterialTheme.colorScheme.onBackground)

        // Sign picker
        var signMenu by remember { mutableStateOf(false) }
        Box {
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .clickable { signMenu = true }
                    .padding(vertical = 8.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Text("Sign: ", style = MaterialTheme.typography.bodyLarge, color = MaterialTheme.colorScheme.onSurfaceVariant)
                Text(RASHI_NAMES[vm.sign], fontWeight = FontWeight.SemiBold, color = MaterialTheme.colorScheme.onSurface)
                Spacer(Modifier.fillMaxWidth(0.9f))
                Icon(Icons.Filled.ArrowDropDown, contentDescription = "Pick sign")
            }
            DropdownMenu(expanded = signMenu, onDismissRequest = { signMenu = false }) {
                RASHI_NAMES.forEachIndexed { i, name ->
                    DropdownMenuItem(text = { Text(name) }, onClick = { vm.chooseSign(i); signMenu = false })
                }
            }
        }

        // Topic chips
        FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            ReadingTopic.entries.forEach { t ->
                FilterChip(
                    selected = vm.topic == t,
                    onClick = { vm.chooseTopic(t) },
                    label = { Text(t.key.replaceFirstChar { it.uppercase() }) },
                )
            }
        }

        // Teaser content
        when (val s = vm.state) {
            is UiState.Loading -> LoadingBox()
            is UiState.Error -> ErrorState(s.message, vm::load)
            is UiState.Success -> Card(
                shape = RoundedCornerShape(16.dp),
                colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surfaceVariant),
                modifier = Modifier.fillMaxWidth(),
            ) {
                Column(Modifier.padding(20.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    Text(s.data.sign_name, style = MaterialTheme.typography.titleMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    Text(s.data.content, style = MaterialTheme.typography.bodyLarge, color = MaterialTheme.colorScheme.onSurface)
                }
            }
            else -> {}
        }

        Spacer(Modifier.height(8.dp))
        Text("Explore", style = MaterialTheme.typography.titleLarge, color = MaterialTheme.colorScheme.onBackground)
        entryCard("Kundli", "Cast a birth chart from date, time, and place.", Routes.KUNDLI, onNavigate)
        entryCard("Palmistry", "Photograph a palm and read the major lines.", Routes.PALMISTRY, onNavigate)
        entryCard("Consult", "Get a personalised reading on a topic that matters.", Routes.CONSULT, onNavigate)
    }
}

@Composable
private fun entryCard(title: String, subtitle: String, route: String, onNavigate: (String) -> Unit) {
    Card(
        shape = RoundedCornerShape(16.dp),
        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface),
        modifier = Modifier.fillMaxWidth().clickable { onNavigate(route) },
    ) {
        Column(Modifier.padding(18.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
            Text(title, style = MaterialTheme.typography.titleMedium, color = MaterialTheme.colorScheme.onSurface)
            Text(subtitle, style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
    }
}