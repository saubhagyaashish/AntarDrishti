package com.example.antardrishti.ui.feature.kundli

import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.HorizontalDivider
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
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import coil3.compose.AsyncImage
import com.example.antardrishti.ui.UiState
import com.example.antardrishti.ui.components.EmptyState
import com.example.antardrishti.ui.components.ErrorState
import com.example.antardrishti.ui.components.PhotoPicker
import com.example.antardrishti.ui.components.ScreenBackground
import com.example.antardrishti.ui.components.VedicCard
import com.example.antardrishti.ui.components.VedicPrimaryButton
import com.example.antardrishti.ui.theme.MarigoldGold
import com.example.antardrishti.ui.theme.SacredMaroon
import org.koin.androidx.compose.koinViewModel

@Composable
fun OcrUploadScreen(
    onBack: () -> Unit,
    vm: OcrViewModel = koinViewModel(),
) {
    val scroll = rememberScrollState()
    var trigger by remember { mutableStateOf(false) }
    PhotoPicker(
        trigger = trigger,
        title = "Scan Kundli Chart",
        subtitle = "Click photo with camera or choose from Google Photos",
        onDismiss = { trigger = false },
        onPicked = { uri ->
            trigger = false
            vm.scan(uri)
        },
    )

    ScreenBackground {
        Column(
            modifier = Modifier.fillMaxSize().verticalScroll(scroll).padding(horizontal = 24.dp, vertical = 16.dp),
            verticalArrangement = Arrangement.spacedBy(16.dp),
        ) {
            Row(verticalAlignment = Alignment.CenterVertically, modifier = Modifier.padding(top = 8.dp)) {
                Text(
                    "‹ ",
                    style = MaterialTheme.typography.headlineLarge,
                    color = SacredMaroon,
                    modifier = Modifier.clickable(onClick = onBack),
                )
                Text("Scan Kundli", style = MaterialTheme.typography.headlineLarge, color = SacredMaroon)
            }
            Text(
                "Upload a kundli screenshot and we'll read the birth details from it.",
                style = MaterialTheme.typography.bodyMedium,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )

            VedicPrimaryButton(
                onClick = { trigger = true },
                modifier = Modifier.fillMaxWidth().height(52.dp),
            ) { Text("Pick a screenshot", style = MaterialTheme.typography.labelLarge) }

            vm.pickedUri?.let { uri ->
                VedicCard(modifier = Modifier.fillMaxWidth()) {
                    AsyncImage(
                        model = uri,
                        contentDescription = "Selected kundli",
                        contentScale = ContentScale.Fit,
                        modifier = Modifier.fillMaxWidth().height(220.dp),
                    )
                }
            }

            when (val s = vm.state) {
                is UiState.Empty -> EmptyState(s.message)
                is UiState.Working -> Text(s.message, style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
                is UiState.Error -> ErrorState(s.message, onRetry = { trigger = true })
                is UiState.Success -> ExtractedDataCard(s.data.extracted_data)
                else -> {}
            }
        }
    }
}

@Composable
private fun ExtractedDataCard(data: com.example.antardrishti.data.remote.dto.OcrExtractionData?) {
    if (data == null) {
        Text("No details could be read.", style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
        return
    }
    VedicCard(modifier = Modifier.fillMaxWidth()) {
        Column(Modifier.padding(18.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
            Text("Extracted details", style = MaterialTheme.typography.titleLarge, color = SacredMaroon)
            HorizontalDivider(color = MarigoldGold.copy(alpha = 0.5f))
            data.name?.let { extractedField("Name", it) }
            data.birth_date?.let { extractedField("Date", it) }
            data.birth_time?.let { extractedField("Time", it) }
            data.birth_place?.let { extractedField("Place", it) }
            Text(
                "Check these before using them to cast a chart.",
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
        }
    }
}

@Composable
private fun extractedField(label: String, value: String) {
    Column {
        Text(label, style = MaterialTheme.typography.labelLarge, color = SacredMaroon)
        Text(value, style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurface, fontWeight = FontWeight.Normal)
    }
}
