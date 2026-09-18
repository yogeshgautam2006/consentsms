package com.consentsms.app.worker

import android.content.Context
import android.util.Log
import androidx.work.CoroutineWorker
import androidx.work.WorkerParameters
import com.consentsms.app.ConsentSMSApp
import com.consentsms.app.data.local.SmsOutboxEntity
import com.consentsms.app.data.remote.SMSEventCreateDto
import com.consentsms.app.data.remote.SmsApiService
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

class SmsUploadWorker(
    appContext: Context,
    workerParams: WorkerParameters
) : CoroutineWorker(appContext, workerParams) {

    override suspend fun doWork(): Result = withContext(Dispatchers.IO) {
        val app = applicationContext as ConsentSMSApp
        val storage = app.secureStorage
        val dao = app.database.smsOutboxDao()

        // 1. Verify consent & sync state
        if (!storage.consentGranted || !storage.syncEnabled) {
            Log.i(TAG, "WorkManager executed but sync is currently disabled.")
            return@withContext Result.success()
        }

        val deviceToken = storage.deviceToken
        val baseUrl = storage.backendUrl

        if (deviceToken.isNullOrEmpty()) {
            Log.w(TAG, "Device token missing. Device registration required.")
            return@withContext Result.failure()
        }

        val api = SmsApiService.create(baseUrl)
        val pendingList = dao.getPendingMessages()

        if (pendingList.isEmpty()) {
            return@withContext Result.success()
        }

        var anyFailed = false

        for (sms in pendingList) {
            try {
                val dto = SMSEventCreateDto(
                    externalMessageId = sms.externalMessageId,
                    sender = sms.sender,
                    body = sms.body,
                    receivedAtIso = sms.receivedAtIso
                )

                val response = api.uploadSmsEvent(deviceToken, dto)

                if (response.isSuccessful) {
                    val ack = response.body()
                    if (ack != null && ack.accepted) {
                        dao.markSynced(sms.id)
                        Log.i(TAG, "Successfully synced SMS ${sms.externalMessageId} to server (Duplicate=${ack.duplicate})")
                    } else {
                        val reason = ack?.reason ?: "Server rejected payload"
                        dao.markFailed(sms.id, reason)
                        Log.w(TAG, "Server rejected SMS ${sms.externalMessageId}: $reason")
                    }
                } else {
                    val code = response.code()
                    val errBody = response.errorBody()?.string() ?: "HTTP $code"
                    dao.markFailed(sms.id, errBody)

                    // Immediate credential revocation / unauthorized handling
                    if (code == 401 || code == 403) {
                        Log.e(TAG, "Device unauthorized (HTTP $code). Revoking local credentials and stopping sync.")
                        storage.syncEnabled = false
                        storage.clearCredentials()
                        return@withContext Result.failure()
                    }

                    anyFailed = true
                }
            } catch (e: Exception) {
                Log.e(TAG, "Network exception uploading SMS ${sms.externalMessageId}: ${e.message}")
                dao.markFailed(sms.id, e.message ?: "Network error")
                anyFailed = true
            }
        }

        return@withContext if (anyFailed) Result.retry() else Result.success()
    }

    companion object {
        private const val TAG = "SmsUploadWorker"
    }
}
