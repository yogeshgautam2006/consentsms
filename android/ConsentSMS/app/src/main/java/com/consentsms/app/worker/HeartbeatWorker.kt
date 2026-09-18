package com.consentsms.app.worker

import android.content.Context
import android.util.Log
import androidx.work.CoroutineWorker
import androidx.work.WorkerParameters
import com.consentsms.app.ConsentSMSApp
import com.consentsms.app.data.remote.SmsApiService
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

class HeartbeatWorker(
    appContext: Context,
    workerParams: WorkerParameters
) : CoroutineWorker(appContext, workerParams) {

    override suspend fun doWork(): Result = withContext(Dispatchers.IO) {
        val app = applicationContext as ConsentSMSApp
        val storage = app.secureStorage

        val deviceId = storage.deviceId
        val deviceToken = storage.deviceToken
        val baseUrl = storage.backendUrl

        if (deviceId.isNullOrEmpty() || deviceToken.isNullOrEmpty()) {
            return@withContext Result.success()
        }

        try {
            val api = SmsApiService.create(baseUrl)
            val response = api.sendHeartbeat(deviceId, deviceToken)
            if (response.isSuccessful) {
                Log.d(TAG, "Heartbeat acknowledged by server.")
            }
        } catch (e: Exception) {
            Log.w(TAG, "Heartbeat failed: ${e.message}")
        }

        Result.success()
    }

    companion object {
        private const val TAG = "HeartbeatWorker"
    }
}
