package com.consentsms.app.data.remote

import com.google.gson.annotations.SerializedName

data class DeviceRegisterRequestDto(
    @SerializedName("device_name") val deviceName: String,
    @SerializedName("device_identifier") val deviceIdentifier: String,
    @SerializedName("platform") val platform: String = "Android",
    @SerializedName("app_version") val appVersion: String = "1.0.0"
)

data class DeviceRegisterResponseDto(
    @SerializedName("device_id") val deviceId: String,
    @SerializedName("device_token") val deviceToken: String,
    @SerializedName("device_name") val deviceName: String,
    @SerializedName("sync_enabled") val syncEnabled: Boolean
)

data class SMSEventCreateDto(
    @SerializedName("external_message_id") val externalMessageId: String,
    @SerializedName("sender") val sender: String,
    @SerializedName("body") val body: String,
    @SerializedName("received_at") val receivedAtIso: String
)

data class SMSEventAckDto(
    @SerializedName("accepted") val accepted: Boolean,
    @SerializedName("message_id") val messageId: String?,
    @SerializedName("duplicate") val duplicate: Boolean,
    @SerializedName("reason") val reason: String?
)

data class DeviceSyncStatusRequestDto(
    @SerializedName("sync_enabled") val syncEnabled: Boolean
)

data class EnrollmentCompleteRequestDto(
    @SerializedName("enrollment_code") val enrollmentCode: String,
    @SerializedName("device_name") val deviceName: String,
    @SerializedName("device_identifier") val deviceIdentifier: String,
    @SerializedName("platform") val platform: String = "Android",
    @SerializedName("app_version") val appVersion: String = "1.0.0"
)

data class EnrollmentCompleteResponseDto(
    @SerializedName("device_id") val deviceId: String,
    @SerializedName("device_token") val deviceToken: String,
    @SerializedName("device_name") val deviceName: String,
    @SerializedName("sync_enabled") val syncEnabled: Boolean
)
