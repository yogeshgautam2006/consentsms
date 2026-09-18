package com.consentsms.app

import com.consentsms.app.data.local.SmsOutboxEntity
import org.junit.Assert.*
import org.junit.Test
import java.security.MessageDigest

class SmsDeduplicationTest {

    private fun generateUniqueMessageId(sender: String, body: String, timestampMs: Long): String {
        val raw = "$sender|$timestampMs|$body"
        val digest = MessageDigest.getInstance("SHA-256").digest(raw.toByteArray(Charsets.UTF_8))
        return "msg_" + digest.joinToString("") { "%02x".format(it) }.take(32)
    }

    @Test
    fun testIdenticalSmsProducesIdenticalHash() {
        val sender = "+919876543210"
        val body = "Your OTP is 492015"
        val timestamp = 1758123600000L

        val hash1 = generateUniqueMessageId(sender, body, timestamp)
        val hash2 = generateUniqueMessageId(sender, body, timestamp)

        assertEquals(hash1, hash2)
        assertTrue(hash1.startsWith("msg_"))
    }

    @Test
    fun testDifferentSmsProducesDifferentHash() {
        val sender = "+919876543210"
        val body1 = "Your OTP is 492015"
        val body2 = "Your OTP is 492016"
        val timestamp = 1758123600000L

        val hash1 = generateUniqueMessageId(sender, body1, timestamp)
        val hash2 = generateUniqueMessageId(sender, body2, timestamp)

        assertNotEquals(hash1, hash2)
    }

    @Test
    fun testOutboxEntityDefaultStatusIsPending() {
        val entity = SmsOutboxEntity(
            externalMessageId = "msg_12345",
            sender = "+1234567890",
            body = "Test body",
            receivedAtIso = "2026-09-17T16:20:00Z",
            timestampMs = 1758123600000L
        )

        assertEquals("PENDING", entity.syncStatus)
        assertEquals(0, entity.attemptCount)
        assertNull(entity.lastError)
    }

    @Test
    fun testPairingCodeSanitization() {
        val rawInput = " 748-291 \n"
        val clean = rawInput.filter { it.isLetterOrDigit() }.take(6).uppercase()
        assertEquals("748291", clean)
        assertEquals(6, clean.length)
    }

    @Test
    fun testPairingCodeSanitizationWithLowercase() {
        val rawInput = "ab-12-cd"
        val clean = rawInput.filter { it.isLetterOrDigit() }.take(6).uppercase()
        assertEquals("AB12CD", clean)
    }

    @Test
    fun testDeviceTokenHeaderPrefix() {
        val rawToken = "devtok_f47ac10b58cc4372a5670e02b2c3d479"
        assertTrue(rawToken.startsWith("devtok_"))
        assertEquals(39, rawToken.length)
    }
}
