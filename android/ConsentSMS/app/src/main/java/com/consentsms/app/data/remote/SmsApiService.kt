package com.consentsms.app.data.remote

import okhttp3.OkHttpClient
import okhttp3.logging.HttpLoggingInterceptor
import retrofit2.Response
import retrofit2.Retrofit
import retrofit2.converter.gson.GsonConverterFactory
import retrofit2.http.Body
import retrofit2.http.Header
import retrofit2.http.POST
import retrofit2.http.Path
import java.util.concurrent.TimeUnit

interface SmsApiService {

    @POST("/api/v1/enrollment/complete")
    suspend fun completeEnrollment(
        @Body request: EnrollmentCompleteRequestDto
    ): Response<EnrollmentCompleteResponseDto>

    @POST("/api/v1/devices/register")
    suspend fun registerDevice(
        @Header("Authorization") userBearerToken: String,
        @Body request: DeviceRegisterRequestDto
    ): Response<DeviceRegisterResponseDto>

    @POST("/api/v1/devices/{device_id}/heartbeat")
    suspend fun sendHeartbeat(
        @Path("device_id") deviceId: String,
        @Header("X-Device-Token") deviceToken: String
    ): Response<Any>

    @POST("/api/v1/devices/{device_id}/sync-status")
    suspend fun updateSyncStatus(
        @Path("device_id") deviceId: String,
        @Header("X-Device-Token") deviceToken: String,
        @Body request: DeviceSyncStatusRequestDto
    ): Response<Any>

    @POST("/api/v1/devices/{device_id}/revoke")
    suspend fun revokeDevice(
        @Path("device_id") deviceId: String,
        @Header("X-Device-Token") deviceToken: String
    ): Response<Any>

    @POST("/api/v1/sms/events")
    suspend fun uploadSmsEvent(
        @Header("X-Device-Token") deviceToken: String,
        @Body event: SMSEventCreateDto
    ): Response<SMSEventAckDto>

    companion object {
        fun create(baseUrl: String): SmsApiService {
            val logging = HttpLoggingInterceptor().apply {
                level = HttpLoggingInterceptor.Level.BODY
            }

            val client = OkHttpClient.Builder()
                .connectTimeout(15, TimeUnit.SECONDS)
                .readTimeout(15, TimeUnit.SECONDS)
                .writeTimeout(15, TimeUnit.SECONDS)
                .addInterceptor(logging)
                .build()

            val cleanUrl = if (baseUrl.endsWith("/")) baseUrl else "$baseUrl/"

            return Retrofit.Builder()
                .baseUrl(cleanUrl)
                .client(client)
                .addConverterFactory(GsonConverterFactory.create())
                .build()
                .create(SmsApiService::class.java)
        }
    }
}
