package com.consentsms.app.data.local

import androidx.room.Dao
import androidx.room.Insert
import androidx.room.OnConflictStrategy
import androidx.room.Query
import androidx.room.Update
import kotlinx.coroutines.flow.Flow

@Dao
interface SmsOutboxDao {

    @Insert(onConflict = OnConflictStrategy.IGNORE)
    suspend fun insertSms(sms: SmsOutboxEntity): Long

    @Query("SELECT * FROM sms_outbox WHERE syncStatus = 'PENDING' ORDER BY timestampMs ASC")
    suspend fun getPendingMessages(): List<SmsOutboxEntity>

    @Query("SELECT * FROM sms_outbox WHERE externalMessageId = :externalId LIMIT 1")
    suspend fun getByExternalId(externalId: String): SmsOutboxEntity?

    @Update
    suspend fun updateSms(sms: SmsOutboxEntity)

    @Query("UPDATE sms_outbox SET syncStatus = 'SYNCED' WHERE id = :id")
    suspend fun markSynced(id: Long)

    @Query("UPDATE sms_outbox SET syncStatus = 'FAILED', attemptCount = attemptCount + 1, lastError = :error WHERE id = :id")
    suspend fun markFailed(id: Long, error: String)

    @Query("SELECT COUNT(*) FROM sms_outbox WHERE syncStatus = 'PENDING'")
    fun getPendingCountFlow(): Flow<Int>

    @Query("SELECT COUNT(*) FROM sms_outbox WHERE syncStatus = 'SYNCED'")
    fun getSyncedCountFlow(): Flow<Int>
}
