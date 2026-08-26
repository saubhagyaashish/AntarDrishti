package com.example.antardrishti.ui.components

import android.net.Uri
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.PickVisualMediaRequest
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect

/**
 * Opens the system photo picker (no runtime permission needed on minSdk 29+) and
 * returns the chosen image [Uri] via [onPicked]. Render this composable once per
 * screen; trigger a pick by sending `true` into [trigger] (each new true fires it).
 */
@Composable
fun PhotoPicker(
    trigger: Boolean,
    onPicked: (Uri) -> Unit,
) {
    val launcher = rememberLauncherForActivityResult(
        contract = ActivityResultContracts.PickVisualMedia(),
    ) { uri -> if (uri != null) onPicked(uri) }

    LaunchedEffect(trigger) {
        if (trigger) {
            launcher.launch(PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageOnly))
        }
    }
}