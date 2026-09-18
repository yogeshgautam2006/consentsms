package com.consentsms.app.data.repository

import android.content.Context
import android.database.Cursor
import android.net.Uri
import android.os.Build
import android.provider.Telephony
import androidx.work.Constraints
import androidx.work.NetworkType
import androidx.work.OneTimeWorkRequestBuilder
import androidx.work.WorkManager
import com.consentsms.app.ConsentSMSApp
import com.consentsms.app.data.local.SmsOutboxEntity
import com.consentsms.app.worker.SmsUploadWorker
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import java.security.MessageDigest
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import java.util.TimeZone
import java.util.UUID

class SmsRepository(private val app: ConsentSMSApp) {

    private val dao = app.database.smsOutboxDao()
    private val storage = app.secureStorage

    fun isSyncActive(): Boolean {
        return storage.consentGranted && storage.syncEnabled
    }

    suspend fun enqueueSmsEvent(
        sender: String,
        body: String,
        timestampMs: Long
    ): Long = withContext(Dispatchers.IO) {
        if (!isSyncActive()) {
            return@withContext -1L
        }

        val externalId = generateUniqueMessageId(sender, body, timestampMs)
        val isoTimestamp = formatIsoUtc(timestampMs)

        val entity = SmsOutboxEntity(
            externalMessageId = externalId,
            sender = sender,
            body = body,
            receivedAtIso = isoTimestamp,
            timestampMs = timestampMs,
            syncStatus = SmsOutboxEntity.STATUS_PENDING
        )

        val rowId = dao.insertSms(entity)
        if (rowId > 0) {
            triggerUploadWorkManager()
        }
        return@withContext rowId
    }

    suspend fun syncHistoricalMessages(context: Context, maxCount: Int = 50): Int = withContext(Dispatchers.IO) {
        if (!isSyncActive()) return@withContext 0

        var count = 0
        val uri: Uri = Telephony.Sms.Inbox.CONTENT_URI
        val projection = arrayOf(
            Telephony.Sms._ID,
            Telephony.Sms.ADDRESS,
            Telephony.Sms.BODY,
            Telephony.Sms.DATE
        )

        val cursor: Cursor? = context.contentResolver.query(
            uri,
            projection,
            null,
            null,
            "${Telephony.Sms.DATE} DESC LIMIT $maxCount"
        )

        cursor?.use { c ->
            val addressIdx = c.getColumnIndex(Telephony.Sms.ADDRESS)
            val bodyIdx = c.getColumnIndex(Telephony.Sms.BODY)
            val dateIdx = c.getColumnIndex(Telephony.Sms.DATE)

            while (c.moveToNext()) {
                val sender = c.getString(addressIdx) ?: continue
                val body = c.getString(bodyIdx) ?: continue
                val dateMs = c.getLong(dateIdx)

                val externalId = generateUniqueMessageId(sender, body, dateMs)
                val isoTimestamp = formatIsoUtc(dateMs)

                val entity = SmsOutboxEntity(
                    externalMessageId = externalId,
                    sender = sender,
                    body = body,
                    receivedAtIso = isoTimestamp,
                    timestampMs = dateMs,
                    syncStatus = SmsOutboxEntity.STATUS_PENDING
                )

                val inserted = dao.insertSms(entity)
                if (inserted > 0) {
                    count++
                }
            }
        }

        if (count > 0) {
            triggerUploadWorkManager()
        }
        return@withContext count
    }

    fun triggerUploadWorkManager() {
        val constraints = Constraints.Builder()
            .setRequiredNetworkType(NetworkType.CONNECTED)
            .build()

        val uploadWork = OneTimeWorkRequestBuilder<SmsUploadWorker>()
            .setConstraints(constraints)
            .build()

        WorkManager.getInstance(app).enqueue(uploadWork)
    }

    private fun generateUniqueMessageId(sender: String, body: String, timestampMs: Long): String {
        val raw = "$sender|$timestampMs|$body"
        return try {
            val digest = MessageDigest.getInstance("SHA-256").digest(raw.toByteArray(Charsets.UTF_8))
            "msg_" + digest.joinToString("") { "%02x".format(it) }.take(32)
        } catch (e: Exception) {
            "msg_" + UUID.nameUUIDFromBytes(raw.toByteArray()).toString()
        }
    }

    private fun formatIsoUtc(timestampMs: Long): String {
        val sdf = SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ss'Z'", Locale.US)
        sdf.timeZone = TimeZone.getTimeZone("UTC")
        return sdf.format(Date(timestampMs))
    }
}
