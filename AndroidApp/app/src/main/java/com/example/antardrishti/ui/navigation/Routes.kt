package com.example.antardrishti.ui.navigation

import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.BackHand
import androidx.compose.material.icons.filled.DonutLarge
import androidx.compose.material.icons.filled.Home
import androidx.compose.material.icons.filled.SupportAgent
import androidx.compose.ui.graphics.vector.ImageVector

object Routes {
    const val AUTH = "auth"
    const val HOME = "home"
    const val KUNDLI = "kundli"
    const val CHART = "kundli/chart/{profileId}"
    const val OCR = "kundli/ocr"
    const val PALMISTRY = "palmistry"
    const val CONSULT = "consult"

    fun chart(profileId: String) = "kundli/chart/$profileId"
}

/** Top-level destinations shown in the bottom navigation bar. */
enum class Dest(
    val route: String,
    val label: String,
    val icon: ImageVector,
) {
    Home(Routes.HOME, "Home", Icons.Filled.Home),
    Kundli(Routes.KUNDLI, "Kundli", Icons.Filled.DonutLarge),
    Palmistry(Routes.PALMISTRY, "Palmistry", Icons.Filled.BackHand),
    Consult(Routes.CONSULT, "Consult", Icons.Filled.SupportAgent);

    companion object {
        val routes = entries.map { it.route }.toSet()
    }
}