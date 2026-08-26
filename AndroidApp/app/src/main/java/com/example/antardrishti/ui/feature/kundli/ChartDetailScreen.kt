package com.example.antardrishti.ui.feature.kundli

import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.example.antardrishti.data.remote.dto.ChartResult
import com.example.antardrishti.data.remote.dto.NakshatraLord
import com.example.antardrishti.ui.UiState
import com.example.antardrishti.ui.components.ErrorState
import com.example.antardrishti.ui.components.LoadingBox
import com.example.antardrishti.ui.util.Planets
import com.example.antardrishti.ui.util.RASHI_GLYPHS
import com.example.antardrishti.ui.util.RASHI_NAMES
import org.koin.androidx.compose.koinViewModel

@Composable
fun ChartDetailScreen(
    profileId: String,
    onBack: () -> Unit,
    vm: ChartViewModel = koinViewModel(),
) {
    androidx.compose.runtime.LaunchedEffect(profileId) { vm.load(profileId) }

    val scroll = rememberScrollState()
    Column(
        modifier = Modifier.fillMaxSize().verticalScroll(scroll).padding(20.dp),
        verticalArrangement = Arrangement.spacedBy(16.dp),
    ) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Text(
                "‹ ",
                style = MaterialTheme.typography.headlineMedium,
                color = MaterialTheme.colorScheme.primary,
                modifier = Modifier.clickable(onClick = onBack),
            )
            Text("Birth chart", style = MaterialTheme.typography.headlineLarge, color = MaterialTheme.colorScheme.onBackground)
        }

        when (val s = vm.state) {
            is UiState.Loading -> LoadingBox()
            is UiState.Error -> ErrorState(s.message, onRetry = { vm.load(profileId) })
            is UiState.Success -> {
                val chart = s.data
                Text(
                    "Ascendant: ${RASHI_NAMES[chart.ascendant.sign]}",
                    style = MaterialTheme.typography.titleMedium,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                )
                SouthIndianChart(chart)
                DashaSection(chart)
                YogasSection(chart)
            }
            else -> {}
        }
    }
}

@Composable
private fun SouthIndianChart(chart: ChartResult) {
    val bySign = chart.planets.groupBy { it.sign }
    val asc = chart.ascendant.sign
    val outline = MaterialTheme.colorScheme.outline
    val ascColor = MaterialTheme.colorScheme.primary

    Column(modifier = Modifier.fillMaxWidth().aspectRatio(1f)) {
        for (row in 0..3) {
            Row(modifier = Modifier.fillMaxWidth().weight(1f)) {
                for (col in 0..3) {
                    val sign = cellSign(row, col)
                    if (sign < 0) {
                        // Centre 2×2 is the chart's empty heart.
                        Box(
                            modifier = Modifier
                                .weight(1f)
                                .border(0.5.dp, outline)
                                .padding(4.dp),
                            contentAlignment = Alignment.Center,
                        ) {}
                    } else {
                        val isAsc = sign == asc
                        val house = ((asc - sign + 12) % 12) + 1
                        Box(
                            modifier = Modifier
                                .weight(1f)
                                .border(1.dp, if (isAsc) ascColor else outline)
                                .padding(6.dp),
                        ) {
                            Text(
                                "$house",
                                style = MaterialTheme.typography.labelMedium,
                                fontWeight = FontWeight.Bold,
                                color = if (isAsc) ascColor else MaterialTheme.colorScheme.onSurfaceVariant,
                            )
                            Text(
                                RASHI_GLYPHS[sign],
                                modifier = Modifier.align(Alignment.TopEnd),
                                fontSize = 16.sp,
                                color = MaterialTheme.colorScheme.onSurfaceVariant,
                            )
                            val planets = bySign[sign].orEmpty()
                            Text(
                                planets.joinToString("  ") { Planets.glyph(it.body) },
                                modifier = Modifier.align(Alignment.BottomStart),
                                style = MaterialTheme.typography.labelMedium,
                                color = MaterialTheme.colorScheme.onSurface,
                            )
                            if (isAsc) {
                                Text(
                                    "As",
                                    modifier = Modifier.align(Alignment.BottomEnd),
                                    style = MaterialTheme.typography.labelMedium,
                                    fontWeight = FontWeight.Bold,
                                    color = ascColor,
                                )
                            }
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun DashaSection(chart: ChartResult) {
    Text("Vimshottari Dasha", style = MaterialTheme.typography.titleLarge, color = MaterialTheme.colorScheme.onBackground)
    chart.dasha.take(6).forEach { maha ->
        Column(Modifier.fillMaxWidth().padding(vertical = 4.dp)) {
            Text(
                "${NakshatraLord.nameOf(maha.lord)} · ${maha.start.take(10)} → ${maha.end.take(10)}",
                style = MaterialTheme.typography.bodyMedium,
                fontWeight = FontWeight.Medium,
                color = MaterialTheme.colorScheme.onSurface,
            )
            maha.antardashas.firstOrNull()?.let { antar ->
                Text(
                    "  ↳ ${NakshatraLord.nameOf(antar.lord)} · ${antar.start.take(10)} → ${antar.end.take(10)}",
                    style = MaterialTheme.typography.bodyMedium,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                )
            }
        }
    }
}

@Composable
private fun YogasSection(chart: ChartResult) {
    if (chart.yogas.isEmpty()) return
    Text("Yogas", style = MaterialTheme.typography.titleLarge, color = MaterialTheme.colorScheme.onBackground)
    Text(
        chart.yogas.joinToString(", "),
        style = MaterialTheme.typography.bodyMedium,
        color = MaterialTheme.colorScheme.onSurfaceVariant,
    )
}

/** South-Indian fixed sign positions in a 4×4 grid (centre 2×2 empty). -1 = empty. */
private fun cellSign(row: Int, col: Int): Int = when {
    row == 0 && col == 0 -> 11
    row == 0 && col == 1 -> 0
    row == 0 && col == 2 -> 1
    row == 0 && col == 3 -> 2
    row == 1 && col == 0 -> 10
    row == 1 && col == 3 -> 3
    row == 2 && col == 0 -> 9
    row == 2 && col == 3 -> 4
    row == 3 && col == 0 -> 8
    row == 3 && col == 1 -> 7
    row == 3 && col == 2 -> 6
    row == 3 && col == 3 -> 5
    else -> -1
}