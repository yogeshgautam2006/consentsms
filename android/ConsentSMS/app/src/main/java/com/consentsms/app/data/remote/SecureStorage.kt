package com.consentsms.app.data.remote

import android.content.Context
import android.content.SharedPreferences
import androidx.security.crypto.EncryptedSharedPreferences
import androidx.security.crypto.MasterKey

class SecureStorage(context: Context) {

    private val prefs: SharedPreferences = try {
        val masterKey = MasterKey.Builder(context)
            .setKeyScheme(MasterKey.KeyScheme.AES256_GCM)
            .build()

        EncryptedSharedPreferences.create(
            context,
            "consentsms_secure_prefs",
            masterKey,
            EncryptedSharedPreferences.PrefKeyEncryptionScheme.AES256_SIV,
            EncryptedSharedPreferences.PrefValueEncryptionScheme.AES256_GCM
        )
    } catch (e: Exception) {
        // Fallback to standard private prefs if security crypto initialized with legacy keystore
        context.getSharedPreferences("consentsms_fallback_prefs", Context.MODE_PRIVATE)
    }

    var backendUrl: String
        get() = prefs.getString(KEY_BACKEND_URL, DEFAULT_BACKEND_URL) ?: DEFAULT_BACKEND_URL
        set(value) = prefs.edit().putString(KEY_BACKEND_URL, value.trimEnd('/')).apply()

    var userToken: String?
        get() = prefs.getString(KEY_USER_TOKEN, null)
        set(value) = prefs.edit().putString(KEY_USER_TOKEN, value).apply()

    var deviceId: String?
        get() = prefs.getString(KEY_DEVICE_ID, null)
        set(value) = prefs.edit().putString(KEY_DEVICE_ID, value).apply()

    var deviceToken: String?
        get() = prefs.getString(KEY_DEVICE_TOKEN, null)
        set(value) = prefs.edit().putString(KEY_DEVICE_TOKEN, value).apply()

    var syncEnabled: Boolean
        get() = prefs.getBoolean(KEY_SYNC_ENABLED, true)
        set(value) = prefs.edit().putBoolean(KEY_SYNC_ENABLED, value).apply()

    var consentGranted: Boolean
        get() = prefs.getBoolean(KEY_CONSENT_GRANTED, false)
        set(value) = prefs.edit().putBoolean(KEY_CONSENT_GRANTED, value).apply()

    val isEnrolled: Boolean
        get() = !deviceId.isNullOrBlank() && !deviceToken.isNullOrBlank()

    fun clearCredentials() {
        prefs.edit()
            .remove(KEY_USER_TOKEN)
            .remove(KEY_DEVICE_ID)
            .remove(KEY_DEVICE_TOKEN)
            .putBoolean(KEY_SYNC_ENABLED, false)
            .apply()
    }

    fun revokeAllConsent() {
        prefs.edit()
            .remove(KEY_USER_TOKEN)
            .remove(KEY_DEVICE_ID)
            .remove(KEY_DEVICE_TOKEN)
            .putBoolean(KEY_SYNC_ENABLED, false)
            .putBoolean(KEY_CONSENT_GRANTED, false)
            .apply()
    }

    companion object {
        private const val KEY_BACKEND_URL = "backend_url"
        private const val KEY_USER_TOKEN = "user_token"
        private const val KEY_DEVICE_ID = "device_id"
        private const val KEY_DEVICE_TOKEN = "device_token"
        private const val KEY_SYNC_ENABLED = "sync_enabled"
        private const val KEY_CONSENT_GRANTED = "consent_granted"

        // Default backend URL comes from BuildConfig with emulator fallback
        val DEFAULT_BACKEND_URL: String = try {
            com.consentsms.app.BuildConfig.API_BASE_URL
        } catch (_: Throwable) {
            "http://10.0.2.2:8000"
        }
    }
}

