# ConsentSMS Architecture Document

## System Overview

ConsentSMS is a consent-based, privacy-first SMS event synchronization platform for authorized mobile devices. The platform consists of four primary components:

1. **Android Client (Kotlin + Jetpack Compose)**:
   - Captures incoming SMS events via standard `android.provider.Telephony.SMS_RECEIVED` intent broadcasts.
   - Enforces first-launch explicit consent UI prior to invoking Android permission dialogs.
   - Saves SMS events locally to a Room Database outbox.
   - Enqueues background uploads using `WorkManager` with exponential backoff and network constraints over HTTPS.
   - Stores device authentication credentials in `EncryptedSharedPreferences`.

2. **FastAPI Backend Service**:
   - Provides REST endpoints for user authentication, device registration, SMS event ingestion, heartbeat monitoring, and message management.
   - Uses SQLAlchemy (async) for database persistence.
   - Implements duplicate detection using `(device_id, external_message_id)` unique database constraints.
   - Runs an automated background retention cleanup task for purging records older than `SMS_RETENTION_DAYS`.

3. **PostgreSQL Database**:
   - Relational store for `users`, `devices`, `sms_messages`, and `audit_logs`.

4. **React Dashboard (TypeScript + Vite + WebSockets)**:
   - Provides live streaming of incoming SMS events via WebSocket (`/ws/devices/{device_id}`).
   - Features device status badges (`ONLINE`, `OFFLINE`, `LAST SEEN`), sync toggles, message search/filtering, and destructive action modals.

---

## High-Level Data Flow

```
+--------------------------+
|  Incoming SMS Broadcast  |
+------------+-------------+
             |
             v
+--------------------------+
| SmsReceiver (Consent OK?)|
+------------+-------------+
             | YES
             v
+--------------------------+
|  Room Local Outbox DB    |
+------------+-------------+
             |
             v
+--------------------------+     HTTPS (X-Device-Token)
|   WorkManager Upload     |--------------------------------+
+--------------------------+                                |
                                                            v
+---------------------------------------------------------------+
|                        FastAPI Backend                        |
|  1. Authenticate Device Token                                 |
|  2. Verify sync_enabled == True                               |
|  3. Deduplicate (device_id, external_message_id)              |
|  4. Insert into PostgreSQL                                    |
|  5. Publish to WebSocket Manager                              |
+------------------------------+--------------------------------+
                               |
                               v
+---------------------------------------------------------------+
|                       React Web Dashboard                     |
|  - Real-time WebSocket event received                         |
|  - UI updates live without refreshing                         |
+---------------------------------------------------------------+
```
