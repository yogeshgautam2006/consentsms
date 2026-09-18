package com.consentsms.app.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.consentsms.app.ConsentSMSApp
import android.os.Build
import android.widget.Toast
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.style.TextAlign
import com.consentsms.app.data.remote.DeviceSyncStatusRequestDto
import com.consentsms.app.data.remote.EnrollmentCompleteRequestDto
import com.consentsms.app.data.remote.SmsApiService
import com.consentsms.app.data.repository.SmsRepository
import kotlinx.coroutines.launch

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun MainScreen(
    app: ConsentSMSApp,
    onRevokePermission: () -> Unit
) {
    val storage = app.secureStorage
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    val dao = app.database.smsOutboxDao()

    var syncEnabled by remember { mutableStateOf(storage.syncEnabled) }
    var isEnrolled by remember { mutableStateOf(storage.isEnrolled) }
    var deviceId by remember { mutableStateOf(storage.deviceId) }
    var backendUrl by remember { mutableStateOf(storage.backendUrl) }

    // Enrollment inputs & state
    var pairingCodeInput by remember { mutableStateOf("") }
    var isPairing by remember { mutableStateOf(false) }
    var pairingError by remember { mutableStateOf<String?>(null) }
    var showAdvancedSettings by remember { mutableStateOf(false) }

    // Historical sync dialog & state
    var showHistoricalSyncDialog by remember { mutableStateOf(false) }
    var isSyncingHistorical by remember { mutableStateOf(false) }
    var syncResultMsg by remember { mutableStateOf<String?>(null) }

    // Revocation dialog & state
    var showRevokeDialog by remember { mutableStateOf(false) }
    var isRevoking by remember { mutableStateOf(false) }

    val pendingCountFlow = dao.getPendingCountFlow().collectAsState(initial = 0)
    val syncedCountFlow = dao.getSyncedCountFlow().collectAsState(initial = 0)

    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text("ConsentSMS Control Center", fontWeight = FontWeight.Bold) },
                colors = TopAppBarDefaults.topAppBarColors(
                    containerColor = Color(0xFF0284C7),
                    titleContentColor = Color.White
                )
            )
        }
    ) { padding ->
        Column(
            modifier = Modifier
                .fillMaxSize()
                .padding(padding)
                .padding(16.dp)
                .verticalScroll(rememberScrollState()),
            verticalArrangement = Arrangement.spacedBy(16.dp)
        ) {
            // 1. PROMINENT SYNC STATUS BANNER
            Card(
                colors = CardDefaults.cardColors(
                    containerColor = if (syncEnabled) Color(0xFFF0FDF4) else Color(0xFFFEF2F2)
                ),
                shape = RoundedCornerShape(16.dp),
                modifier = Modifier.fillMaxWidth()
            ) {
                Column(
                    modifier = Modifier.padding(20.dp),
                    verticalArrangement = Arrangement.spacedBy(12.dp)
                ) {
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.SpaceBetween,
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            Icon(
                                imageVector = if (syncEnabled) Icons.Default.CheckCircle else Icons.Default.Cancel,
                                contentDescription = null,
                                tint = if (syncEnabled) Color(0xFF16A34A) else Color(0xFFDC2626),
                                modifier = Modifier.size(28.dp)
                            )
                            Spacer(modifier = Modifier.width(8.dp))
                            Text(
                                text = "SYNC STATUS: ",
                                fontWeight = FontWeight.Bold,
                                fontSize = 16.sp,
                                color = Color(0xFF1E293B)
                            )
                            Text(
                                text = if (syncEnabled) "ON" else "OFF",
                                fontWeight = FontWeight.ExtraBold,
                                fontSize = 18.sp,
                                color = if (syncEnabled) Color(0xFF16A34A) else Color(0xFFDC2626)
                            )
                        }
                    }

                    Text(
                        text = if (syncEnabled)
                            "SMS synchronization is active. Incoming SMS events will be encrypted and synced."
                        else
                            "Synchronization is STOPPED. No SMS data will be uploaded.",
                        fontSize = 13.sp,
                        color = Color(0xFF475569)
                    )

                    Button(
                        onClick = {
                            val newState = !syncEnabled
                            syncEnabled = newState
                            storage.syncEnabled = newState

                            val currentDevId = storage.deviceId
                            val currentDevToken = storage.deviceToken
                            if (!currentDevId.isNullOrEmpty() && !currentDevToken.isNullOrEmpty()) {
                                scope.launch {
                                    try {
                                        val api = SmsApiService.create(storage.backendUrl)
                                        api.updateSyncStatus(
                                            currentDevId,
                                            currentDevToken,
                                            DeviceSyncStatusRequestDto(newState)
                                        )
                                    } catch (_: Exception) {
                                        // Local state is authoritative
                                    }
                                }
                            }
                        },
                        colors = ButtonDefaults.buttonColors(
                            containerColor = if (syncEnabled) Color(0xFFDC2626) else Color(0xFF16A34A)
                        ),
                        modifier = Modifier.fillMaxWidth(),
                        shape = RoundedCornerShape(10.dp)
                    ) {
                        Icon(
                            imageVector = if (syncEnabled) Icons.Default.Pause else Icons.Default.PlayArrow,
                            contentDescription = null
                        )
                        Spacer(modifier = Modifier.width(6.dp))
                        Text(
                            text = if (syncEnabled) "STOP SYNC" else "RESUME SYNC",
                            fontWeight = FontWeight.Bold
                        )
                    }
                }
            }

            // 2. DEVICE ENROLLMENT / PAIRING CARD
            Card(
                colors = CardDefaults.cardColors(containerColor = Color.White),
                shape = RoundedCornerShape(16.dp),
                elevation = CardDefaults.cardElevation(defaultElevation = 2.dp),
                modifier = Modifier.fillMaxWidth()
            ) {
                Column(
                    modifier = Modifier.padding(20.dp),
                    verticalArrangement = Arrangement.spacedBy(12.dp)
                ) {
                    if (isEnrolled) {
                        // ENROLLED STATE
                        Row(
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.spacedBy(10.dp)
                        ) {
                            Box(
                                modifier = Modifier
                                    .size(36.dp)
                                    .background(Color(0xFFE0F2FE), RoundedCornerShape(8.dp)),
                                contentAlignment = Alignment.Center
                            ) {
                                Icon(
                                    imageVector = Icons.Default.Smartphone,
                                    contentDescription = null,
                                    tint = Color(0xFF0284C7),
                                    modifier = Modifier.size(22.dp)
                                )
                            }
                            Column {
                                Text(
                                    text = "Device Paired & Authenticated",
                                    fontWeight = FontWeight.Bold,
                                    fontSize = 15.sp,
                                    color = Color(0xFF0F172A)
                                )
                                Text(
                                    text = "Device ID: ${deviceId?.take(8)}...",
                                    fontSize = 12.sp,
                                    color = Color(0xFF64748B)
                                )
                            }
                        }

                        Surface(
                            shape = RoundedCornerShape(8.dp),
                            color = Color(0xFFF1F5F9),
                            modifier = Modifier.fillMaxWidth()
                        ) {
                            Row(
                                modifier = Modifier.padding(10.dp),
                                horizontalArrangement = Arrangement.SpaceBetween,
                                verticalAlignment = Alignment.CenterVertically
                            ) {
                                Text(
                                    text = "Server: ${backendUrl.removePrefix("http://").removePrefix("https://")}",
                                    fontSize = 12.sp,
                                    color = Color(0xFF475569)
                                )
                                Text(
                                    text = "✓ SECURE",
                                    fontWeight = FontWeight.Bold,
                                    fontSize = 11.sp,
                                    color = Color(0xFF16A34A)
                                )
                            }
                        }
                    } else {
                        // NOT ENROLLED: 6-DIGIT CODE PAIRING INTERFACE
                        Row(
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.spacedBy(10.dp)
                        ) {
                            Icon(
                                imageVector = Icons.Default.Key,
                                contentDescription = null,
                                tint = Color(0xFF0284C7),
                                modifier = Modifier.size(24.dp)
                            )
                            Text(
                                text = "Pair with Web Dashboard",
                                fontWeight = FontWeight.Bold,
                                fontSize = 16.sp,
                                color = Color(0xFF0F172A)
                            )
                        }

                        Text(
                            text = "Generate a 6-digit pairing code on your ConsentSMS dashboard (Devices -> Pair Device) and enter it below to securely link this device.",
                            fontSize = 13.sp,
                            color = Color(0xFF475569),
                            lineHeight = 18.sp
                        )

                        OutlinedTextField(
                            value = pairingCodeInput,
                            onValueChange = { input ->
                                val clean = input.filter { it.isLetterOrDigit() }.take(6).uppercase()
                                pairingCodeInput = clean
                            },
                            label = { Text("6-Digit Pairing Code") },
                            placeholder = { Text("e.g. 748291") },
                            singleLine = true,
                            keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number),
                            textStyle = LocalTextStyle.current.copy(
                                fontSize = 20.sp,
                                fontWeight = FontWeight.Bold,
                                textAlign = TextAlign.Center,
                                letterSpacing = 4.sp,
                                fontFamily = FontFamily.Monospace
                            ),
                            modifier = Modifier.fillMaxWidth()
                        )

                        pairingError?.let { err ->
                            Text(
                                text = err,
                                color = Color(0xFFDC2626),
                                fontSize = 12.sp,
                                fontWeight = FontWeight.Medium
                            )
                        }

                        Button(
                            onClick = {
                                if (pairingCodeInput.length != 6) {
                                    pairingError = "Please enter a valid 6-digit pairing code."
                                    return@Button
                                }
                                scope.launch {
                                    isPairing = true
                                    pairingError = null
                                    try {
                                        val api = SmsApiService.create(backendUrl)
                                        val req = EnrollmentCompleteRequestDto(
                                            enrollmentCode = pairingCodeInput.trim(),
                                            deviceName = "${Build.MANUFACTURER} ${Build.MODEL}".trim().ifEmpty { "Android Device" },
                                            deviceIdentifier = Build.FINGERPRINT.take(64).ifEmpty { "android-device" }
                                        )
                                        val resp = api.completeEnrollment(req)
                                        if (resp.isSuccessful && resp.body() != null) {
                                            val data = resp.body()!!
                                            storage.deviceId = data.deviceId
                                            storage.deviceToken = data.deviceToken
                                            storage.syncEnabled = data.syncEnabled
                                            storage.consentGranted = true

                                            deviceId = data.deviceId
                                            isEnrolled = true
                                            syncEnabled = data.syncEnabled
                                            Toast.makeText(context, "Device successfully paired!", Toast.LENGTH_SHORT).show()
                                        } else {
                                            val errorBody = resp.errorBody()?.string() ?: ""
                                            pairingError = if (resp.code() == 400 || resp.code() == 404) {
                                                "Invalid or expired pairing code. Please generate a new code from dashboard."
                                            } else {
                                                "Pairing failed: ${resp.message()} ($errorBody)"
                                            }
                                        }
                                    } catch (e: Exception) {
                                        pairingError = "Connection error: ${e.localizedMessage ?: "Could not reach backend"}"
                                    } finally {
                                        isPairing = false
                                    }
                                }
                            },
                            modifier = Modifier.fillMaxWidth(),
                            shape = RoundedCornerShape(10.dp),
                            enabled = !isPairing && pairingCodeInput.length == 6,
                            colors = ButtonDefaults.buttonColors(containerColor = Color(0xFF0284C7))
                        ) {
                            if (isPairing) {
                                CircularProgressIndicator(
                                    modifier = Modifier.size(18.dp),
                                    color = Color.White,
                                    strokeWidth = 2.dp
                                )
                                Spacer(modifier = Modifier.width(8.dp))
                                Text("Verifying Code...")
                            } else {
                                Text("Connect Device", fontWeight = FontWeight.Bold)
                            }
                        }

                        // Advanced Server URL Collapsible (Only visible in DEBUG builds)
                        if (com.consentsms.app.BuildConfig.DEBUG) {
                            TextButton(
                                onClick = { showAdvancedSettings = !showAdvancedSettings },
                                modifier = Modifier.align(Alignment.CenterHorizontally)
                            ) {
                                Text(
                                    text = if (showAdvancedSettings) "Hide Server URL" else "Advanced: Server URL",
                                    fontSize = 12.sp,
                                    color = Color(0xFF64748B)
                                )
                            }

                            if (showAdvancedSettings) {
                                OutlinedTextField(
                                    value = backendUrl,
                                    onValueChange = {
                                        backendUrl = it
                                        storage.backendUrl = it
                                    },
                                    label = { Text("API Base URL") },
                                    singleLine = true,
                                    modifier = Modifier.fillMaxWidth(),
                                    textStyle = LocalTextStyle.current.copy(fontSize = 13.sp)
                                )
                            }
                        }
                    }
                }
            }

            // 3. OUTBOX STATS CARD
            Card(
                colors = CardDefaults.cardColors(containerColor = Color.White),
                shape = RoundedCornerShape(16.dp),
                elevation = CardDefaults.cardElevation(defaultElevation = 2.dp),
                modifier = Modifier.fillMaxWidth()
            ) {
                Row(
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(16.dp),
                    horizontalArrangement = Arrangement.SpaceAround
                ) {
                    Column(horizontalAlignment = Alignment.CenterHorizontally) {
                        Text("PENDING QUEUE", fontSize = 11.sp, fontWeight = FontWeight.Bold, color = Color(0xFF64748B))
                        Text("${pendingCountFlow.value}", fontSize = 22.sp, fontWeight = FontWeight.Bold, color = Color(0xFF0284C7))
                    }
                    Box(modifier = Modifier.height(40.dp).width(1.dp).background(Color(0xFFCBD5E1)))
                    Column(horizontalAlignment = Alignment.CenterHorizontally) {
                        Text("SYNCED TO CLOUD", fontSize = 11.sp, fontWeight = FontWeight.Bold, color = Color(0xFF64748B))
                        Text("${syncedCountFlow.value}", fontSize = 22.sp, fontWeight = FontWeight.Bold, color = Color(0xFF16A34A))
                    }
                }
            }

            // 4. EXPLICIT HISTORICAL SMS SYNC CONTROL
            Card(
                colors = CardDefaults.cardColors(containerColor = Color(0xFFF8FAFC)),
                shape = RoundedCornerShape(16.dp),
                modifier = Modifier.fillMaxWidth()
            ) {
                Column(
                    modifier = Modifier.padding(16.dp),
                    verticalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    Text("Existing SMS Synchronization", fontWeight = FontWeight.Bold, fontSize = 15.sp)
                    Text(
                        text = "Historical SMS messages are NOT uploaded automatically. Tap below if you explicitly wish to synchronize recent inbox messages.",
                        fontSize = 12.sp,
                        color = Color(0xFF64748B),
                        lineHeight = 17.sp
                    )

                    syncResultMsg?.let { msg ->
                        Text(
                            text = msg,
                            fontSize = 12.sp,
                            fontWeight = FontWeight.SemiBold,
                            color = Color(0xFF0284C7)
                        )
                    }

                    OutlinedButton(
                        onClick = { showHistoricalSyncDialog = true },
                        modifier = Modifier.fillMaxWidth(),
                        enabled = syncEnabled && isEnrolled && !isSyncingHistorical
                    ) {
                        if (isSyncingHistorical) {
                            CircularProgressIndicator(modifier = Modifier.size(16.dp), strokeWidth = 2.dp)
                            Spacer(modifier = Modifier.width(6.dp))
                            Text("Syncing Inbox...")
                        } else {
                            Icon(imageVector = Icons.Default.Sync, contentDescription = null, modifier = Modifier.size(18.dp))
                            Spacer(modifier = Modifier.width(6.dp))
                            Text("Sync Existing Messages")
                        }
                    }
                }
            }

            // 5. REVOKE ACCESS & WIPE
            OutlinedButton(
                onClick = { showRevokeDialog = true },
                modifier = Modifier.fillMaxWidth(),
                colors = ButtonDefaults.outlinedButtonColors(contentColor = Color(0xFFDC2626)),
                shape = RoundedCornerShape(10.dp)
            ) {
                Icon(imageVector = Icons.Default.Lock, contentDescription = null, modifier = Modifier.size(18.dp))
                Spacer(modifier = Modifier.width(6.dp))
                Text("Revoke Access / Revoke Consent", fontWeight = FontWeight.Bold)
            }
        }
    }

    // HISTORICAL SYNC CONFIRMATION DIALOG
    if (showHistoricalSyncDialog) {
        AlertDialog(
            onDismissRequest = { showHistoricalSyncDialog = false },
            title = { Text("Confirm Historical SMS Sync", fontWeight = FontWeight.Bold) },
            text = {
                Text(
                    "You are requesting to synchronize recent inbox SMS messages to the configured ConsentSMS server.\n\n" +
                            "This action will read inbox messages, generate deduplicated event records, and upload them via encrypted HTTPS."
                )
            },
            confirmButton = {
                Button(
                    onClick = {
                        showHistoricalSyncDialog = false
                        scope.launch {
                            isSyncingHistorical = true
                            syncResultMsg = "Syncing historical inbox messages..."
                            try {
                                val repo = SmsRepository(app)
                                val syncedCount = repo.syncHistoricalMessages(context, maxCount = 50)
                                syncResultMsg = "Historical sync queued $syncedCount message(s)."
                            } catch (e: Exception) {
                                syncResultMsg = "Historical sync failed: ${e.message}"
                            } finally {
                                isSyncingHistorical = false
                            }
                        }
                    }
                ) {
                    Text("Proceed with Sync")
                }
            },
            dismissButton = {
                TextButton(onClick = { showHistoricalSyncDialog = false }) {
                    Text("Cancel")
                }
            }
        )
    }

    // REVOCATION CONFIRMATION DIALOG
    if (showRevokeDialog) {
        AlertDialog(
            onDismissRequest = { if (!isRevoking) showRevokeDialog = false },
            title = { Text("Revoke All SMS Access?", fontWeight = FontWeight.Bold, color = Color(0xFFDC2626)) },
            text = {
                Text(
                    "This will immediately:\n" +
                            "• Invalidate device authentication credentials on the server\n" +
                            "• Erase all stored local keys\n" +
                            "• Stop all SMS synchronization immediately\n" +
                            "• Return to the consent screen requiring explicit re-authorization."
                )
            },
            confirmButton = {
                Button(
                    onClick = {
                        scope.launch {
                            isRevoking = true
                            val devId = storage.deviceId
                            val devToken = storage.deviceToken
                            if (!devId.isNullOrEmpty() && !devToken.isNullOrEmpty()) {
                                try {
                                    val api = SmsApiService.create(storage.backendUrl)
                                    api.revokeDevice(devId, devToken)
                                } catch (_: Exception) {
                                    // Local wipe is mandatory
                                }
                            }
                            storage.revokeAllConsent()
                            isRevoking = false
                            showRevokeDialog = false
                            onRevokePermission()
                        }
                    },
                    colors = ButtonDefaults.buttonColors(containerColor = Color(0xFFDC2626)),
                    enabled = !isRevoking
                ) {
                    if (isRevoking) {
                        CircularProgressIndicator(modifier = Modifier.size(16.dp), color = Color.White, strokeWidth = 2.dp)
                        Spacer(modifier = Modifier.width(6.dp))
                        Text("Revoking...")
                    } else {
                        Text("Revoke Credentials & Stop")
                    }
                }
            },
            dismissButton = {
                TextButton(
                    onClick = { showRevokeDialog = false },
                    enabled = !isRevoking
                ) {
                    Text("Cancel")
                }
            }
        )
    }
}
