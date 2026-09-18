package com.consentsms.app.data.local

import androidx.room.Entity
import androidx.room.Index
import androidx.room.PrimaryKey

@Entity(
    tableName = "sms_outbox",
    indices = [
        Index(value = ["externalMessageId"], unique = true),
        Index(value = ["syncStatus"])
    ]
)
data class SmsOutboxEntity(
    @PrimaryKey(autoGenerate = true)
    val id: Long = 0,
    val externalMessageId: String,
    val sender: String,
    val body: String,
    val receivedAtIso: String,
    val timestampMs: Long,
    val syncStatus: String = STATUS_PENDING, // PENDING, SYNCED, FAILED
    val attemptCount: Int = 0,
    val lastError: String? = null
) {
    companion object {
        const val STATUS_PENDING = "PENDING"
        const val STATUS_SYNCED = "SYNCED"
        const val STATUS_FAILED = "FAILED"
    }
}
