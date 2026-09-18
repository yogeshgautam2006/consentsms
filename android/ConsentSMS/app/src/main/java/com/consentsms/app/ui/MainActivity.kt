package com.consentsms.app.ui

import android.Manifest
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.provider.Settings
import android.widget.Toast
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.*
import androidx.core.content.ContextCompat
import androidx.work.PeriodicWorkRequestBuilder
import androidx.work.WorkManager
import com.consentsms.app.ConsentSMSApp
import com.consentsms.app.worker.HeartbeatWorker
import java.util.concurrent.TimeUnit

class MainActivity : ComponentActivity() {

    private lateinit var app: ConsentSMSApp
    private var isConsentGrantedState by mutableStateOf(false)
    private var showPermanentlyDeniedDialog by mutableStateOf(false)

    private val permissionLauncher = registerForActivityResult(
        ActivityResultContracts.RequestMultiplePermissions()
    ) { permissions ->
        val receiveSmsGranted = permissions[Manifest.permission.RECEIVE_SMS] == true

        if (receiveSmsGranted) {
            app.secureStorage.consentGranted = true
            app.secureStorage.syncEnabled = true
            updateConsentState()
            scheduleHeartbeat()
            Toast.makeText(this, "SMS Access Granted. Synchronization Ready.", Toast.LENGTH_SHORT).show()
        } else {
            val shouldShowRationale = shouldShowRequestPermissionRationale(Manifest.permission.RECEIVE_SMS)
            if (!shouldShowRationale) {
                // Permanently denied
                showPermanentlyDeniedDialog = true
            } else {
                Toast.makeText(this, "SMS permission denied. Synchronization cannot run.", Toast.LENGTH_LONG).show()
            }
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        app = applicationContext as ConsentSMSApp
        updateConsentState()

        setContent {
            if (!isConsentGrantedState) {
                ConsentScreen(
                    onGrantConsent = {
                        requestSmsPermissions()
                    },
                    onShowPrivacyInfo = {}
                )
            } else {
                MainScreen(
                    app = app,
                    onRevokePermission = {
                        app.secureStorage.revokeAllConsent()
                        updateConsentState()
                        Toast.makeText(this, "Consent Revoked. Synchronization stopped.", Toast.LENGTH_SHORT).show()
                    }
                )
            }

            if (showPermanentlyDeniedDialog) {
                AlertDialog(
                    onDismissRequest = { showPermanentlyDeniedDialog = false },
                    title = { Text("SMS Permission Permanently Denied") },
                    text = {
                        Text(
                            "Android SMS permission was permanently denied. " +
                                    "To enable consent-based synchronization, please open App Settings and grant SMS permission manually."
                        )
                    },
                    confirmButton = {
                        TextButton(onClick = {
                            showPermanentlyDeniedDialog = false
                            val intent = Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS).apply {
                                data = Uri.fromParts("package", packageName, null)
                            }
                            startActivity(intent)
                        }) {
                            Text("Open App Settings")
                        }
                    },
                    dismissButton = {
                        TextButton(onClick = { showPermanentlyDeniedDialog = false }) {
                            Text("Cancel")
                        }
                    }
                )
            }
        }
    }

    override fun onResume() {
        super.onResume()
        updateConsentState()
    }

    private fun updateConsentState() {
        isConsentGrantedState = app.secureStorage.consentGranted && hasSmsPermission()
    }

    private fun hasSmsPermission(): Boolean {
        return ContextCompat.checkSelfPermission(
            this,
            Manifest.permission.RECEIVE_SMS
        ) == PackageManager.PERMISSION_GRANTED
    }

    private fun requestSmsPermissions() {
        val permissionsToRequest = mutableListOf(
            Manifest.permission.RECEIVE_SMS,
            Manifest.permission.READ_SMS
        )
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            permissionsToRequest.add(Manifest.permission.POST_NOTIFICATIONS)
        }
        permissionLauncher.launch(permissionsToRequest.toTypedArray())
    }

    private fun scheduleHeartbeat() {
        val heartbeatRequest = PeriodicWorkRequestBuilder<HeartbeatWorker>(15, TimeUnit.MINUTES)
            .build()
        WorkManager.getInstance(this).enqueue(heartbeatRequest)
    }
}
