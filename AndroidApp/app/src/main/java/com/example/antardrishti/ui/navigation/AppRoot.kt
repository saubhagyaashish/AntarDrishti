package com.example.antardrishti.ui.navigation

import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.NavigationBarItemDefaults
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.example.antardrishti.ui.theme.SacredMaroon
import com.example.antardrishti.ui.theme.SaffronGlow
import androidx.navigation.NavGraph.Companion.findStartDestination
import androidx.navigation.NavType
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.currentBackStackEntryAsState
import androidx.navigation.compose.rememberNavController
import androidx.navigation.navArgument
import com.example.antardrishti.BuildConfig
import com.example.antardrishti.data.repository.AuthRepository
import com.example.antardrishti.ui.feature.auth.AuthScreen
import com.example.antardrishti.ui.feature.consult.ConsultScreen
import com.example.antardrishti.ui.feature.home.HomeScreen
import com.example.antardrishti.ui.feature.kundli.ChartDetailScreen
import com.example.antardrishti.ui.feature.kundli.KundliScreen
import com.example.antardrishti.ui.feature.kundli.OcrUploadScreen
import com.example.antardrishti.ui.feature.palmistry.PalmistryScreen
import org.koin.compose.koinInject

@Composable
fun AppRoot() {
    val navController = rememberNavController()
    val auth = koinInject<AuthRepository>()
    val token by auth.accessTokenFlow.collectAsState(initial = null)

    if (token == null) {
        if (BuildConfig.DEBUG) {
            // Local dev: skip the login screen. Sign in (or sign up) a fixed dev
            // account in the background; accessTokenFlow emits on success and this
            // composable recomposes into the main shell. Release builds show the
            // real AuthScreen.
            LaunchedEffect(Unit) { auth.ensureDevSignIn() }
            Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                CircularProgressIndicator()
            }
        } else {
            // Not signed in — the auth gate. On success the access-token flow emits
            // and this composable recomposes into the main shell.
            AuthScreen()
        }
        return
    }

    val backStack by navController.currentBackStackEntryAsState()
    val currentRoute = backStack?.destination?.route
    val showBar = currentRoute in Dest.routes

    Scaffold(
        bottomBar = {
            if (showBar) {
                NavigationBar(
                    containerColor = MaterialTheme.colorScheme.surface,
                    tonalElevation = 0.dp,
                ) {
                    Dest.entries.forEach { dest ->
                        NavigationBarItem(
                            selected = currentRoute == dest.route,
                            onClick = {
                                navController.navigate(dest.route) {
                                    popUpTo(navController.graph.findStartDestination().id) { saveState = true }
                                    launchSingleTop = true
                                    restoreState = true
                                }
                            },
                            icon = { Icon(dest.icon, contentDescription = dest.label) },
                            label = { Text(dest.label, style = MaterialTheme.typography.labelLarge) },
                            colors = NavigationBarItemDefaults.colors(
                                selectedIconColor = SacredMaroon,
                                selectedTextColor = SacredMaroon,
                                indicatorColor = SaffronGlow,
                                unselectedIconColor = MaterialTheme.colorScheme.outline,
                                unselectedTextColor = MaterialTheme.colorScheme.outline,
                            ),
                        )
                    }
                }
            }
        },
    ) { padding ->
        NavHost(
            navController = navController,
            startDestination = Routes.HOME,
            modifier = Modifier.padding(padding),
        ) {
            composable(Routes.HOME) {
                HomeScreen(onNavigate = { route ->
                    navController.navigate(route) {
                        popUpTo(navController.graph.findStartDestination().id) { saveState = true }
                        launchSingleTop = true
                        restoreState = true
                    }
                })
            }
            composable(Routes.KUNDLI) {
                KundliScreen(
                    onOpenChart = { id -> navController.navigate(Routes.chart(id)) },
                    onOpenOcr = { navController.navigate(Routes.OCR) },
                )
            }
            composable(
                Routes.CHART,
                arguments = listOf(navArgument("profileId") { type = NavType.StringType }),
            ) { entry ->
                ChartDetailScreen(
                    profileId = entry.arguments?.getString("profileId").orEmpty(),
                    onBack = { navController.popBackStack() },
                )
            }
            composable(Routes.OCR) { OcrUploadScreen(onBack = { navController.popBackStack() }) }
            composable(Routes.PALMISTRY) {
                PalmistryScreen(
                    onNavigateToKundli = {
                        navController.navigate(Routes.KUNDLI) {
                            popUpTo(navController.graph.findStartDestination().id) { saveState = true }
                            launchSingleTop = true
                            restoreState = true
                        }
                    },
                    onNavigateToConsult = {
                        navController.navigate(Routes.CONSULT) {
                            popUpTo(navController.graph.findStartDestination().id) { saveState = true }
                            launchSingleTop = true
                            restoreState = true
                        }
                    },
                )
            }
            composable(Routes.CONSULT) {
                ConsultScreen(onNavigateToKundli = {
                    navController.navigate(Routes.KUNDLI) {
                        popUpTo(navController.graph.findStartDestination().id) { saveState = true }
                        launchSingleTop = true
                        restoreState = true
                    }
                })
            }
        }
    }
}