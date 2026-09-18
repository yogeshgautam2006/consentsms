package com.consentsms.app.receiver

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.provider.Telephony
import android.util.Log
import com.consentsms.app.ConsentSMSApp
import com.consentsms.app.data.repository.SmsRepository
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch

class SmsReceiver : BroadcastReceiver() {

    override fun onReceive(context: Context, intent: Intent) {
        if (intent.action != Telephony.Sms.Intents.SMS_RECEIVED_ACTION) return

        val app = context.applicationContext as? ConsentSMSApp ?: return
        val storage = app.secureStorage

        // 1. Enforce strict consent and sync controls
        if (!storage.consentGranted || !storage.syncEnabled) {
            Log.i(TAG, "SMS received but sync is disabled or consent not granted. Event ignored.")
            return
        }

        // 2. Extract SMS messages from intent PDUs
        val messages = Telephony.Sms.Intents.getMessagesFromIntent(intent)
        if (messages.isNullOrEmpty()) return

        val sender = messages[0].displayOriginatingAddress ?: "Unknown"
        val timestampMs = messages[0].timestampMillis

        // Combine multi-part SMS body segments if applicable
        val bodyBuilder = StringBuilder()
        for (sms in messages) {
            bodyBuilder.append(sms.messageBody)
        }
        val body = bodyBuilder.toString()

        Log.i(TAG, "Valid SMS event received from $sender at $timestampMs")

        // 3. Persist to local outbox & trigger secure upload queue
        val repo = SmsRepository(app)
        val pendingResult = goAsync()
        CoroutineScope(Dispatchers.IO).launch {
            try {
                repo.enqueueSmsEvent(sender = sender, body = body, timestampMs = timestampMs)
            } catch (e: Exception) {
                Log.e(TAG, "Error saving SMS event to outbox: ${e.message}", e)
            } finally {
                pendingResult.finish()
            }
        }
    }

    companion object {
        private const val TAG = "ConsentSMSReceiver"
    }
}
