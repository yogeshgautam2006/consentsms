# ConsentSMS: Consent-Based SMS Synchronization System

ConsentSMS is a production-quality, privacy-first SMS synchronization platform designed exclusively for devices whose owners explicitly authorize SMS access.

> [!IMPORTANT]
> **Strict Consent & Zero-Stealth Guarantee**
> ConsentSMS enforces explicit user authorization, transparent permission screens, visible `SYNC STATUS: ON/OFF` indicators, and immediate `[STOP SYNC]` controls. Stealth mode, hidden app icons, notification interception, accessibility abuse, and root exploits are strictly prohibited and completely omitted.

---

## 1. Architecture

```
┌─────────────────────────────────┐
│     Android Client (Kotlin)     │
│  - Jetpack Compose UI           │
│  - SmsReceiver (SMS_RECEIVED)   │
│  - Room Local Outbox            │
│  - WorkManager Sync Engine      │
│  - EncryptedSharedPreferences   │
└────────────────┬────────────────┘
                 │ HTTPS (X-Device-Token Auth)
                 ▼
┌─────────────────────────────────┐
│       FastAPI Backend           │
│  - Token / JWT Security         │
│  - SMS Event Ingestion Router   │
│  - Device & Heartbeat Service   │
│  - Retention Cleanup Service    │
│  - WebSocket Event Manager      │
└────────┬────────────────┬───────┘
         │                │
         ▼                ▼
┌────────────────┐ ┌────────────────┐
│  PostgreSQL    │ │ WebSockets     │
│ - users        │ └───────┬────────┘
│ - devices      │         │ Real-time Events
│ - sms_messages │         ▼
│ - audit_logs   │ ┌────────────────┐
└────────────────┘ │ React Dashboard│
                   │ (TypeScript)   │
                   └────────────────┘
```

---

## 2. Requirements

- **Python**: 3.11+
- **Node.js**: 18+
- **Android SDK**: API 34 (Android 14) / Min SDK 26 (Android 8.0)
- **Database**: PostgreSQL 16 (or SQLite for dev/test)

---

## 3. Environment Variables Checklist

### Backend (`backend/.env`)
- `DATABASE_URL`: `postgresql+asyncpg://postgres:postgres@localhost:5432/consentsms`
- `JWT_SECRET`: Secret key for JWT signing (min 32 chars)
- `SMS_RETENTION_DAYS`: Number of days to retain SMS records (Default: `30`)
- `CORS_ORIGINS`: Allowed web dashboard origins (e.g. `["http://localhost:5173"]`)

### Dashboard (`dashboard/.env`)
- `VITE_API_BASE_URL`: `http://localhost:8000`
- `VITE_WS_BASE_URL`: `ws://localhost:8000`

---

## 4. Running Locally

### Step 1: Start Backend Server
```bash
cd backend
pip install -r requirements.txt
python -m pytest
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Step 2: Start React Dashboard
```bash
cd dashboard
npm install
npm run dev
```
Open `http://localhost:5173` in your browser.

### Step 3: Launch Docker Compose (Optional)
```bash
cd docker
docker-compose up --build
```

---

## 5. Connecting an Authorized Test Phone

1. Install the APK on your test phone or Android Studio Emulator.
2. Launch **ConsentSMS**. You will see the initial **SMS Synchronization** consent screen explaining what data is captured.
3. Tap **[Grant SMS Access]**. Android's system permission dialog will request `RECEIVE_SMS` permission.
4. Set the **API Base URL**:
   - **Android Emulator**: `http://10.0.2.2:8000`
   - **Physical Phone**: `http://<YOUR_COMPUTER_LOCAL_IP>:8000` (e.g., `http://192.168.1.50:8000`)
5. Copy your user JWT Bearer Token from the dashboard or generate one via `/api/v1/auth/login`.
6. Tap **Register Device**. The phone registers with the backend and stores its device credentials in `EncryptedSharedPreferences`.
7. Send a test SMS to the phone. The app captures the event, stores it in Room Outbox DB, and uploads it to the backend via `WorkManager`.
8. View the incoming message on your React dashboard in real-time via WebSockets!

---

## 6. Security Model

- **Device Token Hashing**: Tokens are hashed with HMAC-SHA256 before storage in PostgreSQL.
- **Zero Plaintext Credentials**: Admin secrets are never hardcoded inside the APK.
- **JWT Authentication**: Web dashboard requests require short-lived JWT tokens.
- **Audit Logging**: All sensitive actions (login, device registration, sync toggle, deletion) produce audit logs.

---

## 7. Privacy Model

- **Explicit Consent**: Consent screen required before requesting permissions.
- **Visible Control**: Prominent `SYNC STATUS: ON/OFF` and `[STOP SYNC]` toggle.
- **Automatic Cleanup**: Server background task purges messages older than `SMS_RETENTION_DAYS`.
- **Explicit Historical Sync**: Existing SMS database is never silently harvested; requires user action (`[Sync Existing Messages]`).

---

## 8. Troubleshooting

- **Emulator Network Connection**: Ensure URL is set to `http://10.0.2.2:8000` instead of `localhost`.
- **Physical Phone Connection**: Ensure firewall allows inbound connections on port 8000 and phone is on the same local network.
- **Permission Denied**: If SMS permission is permanently denied, tap "Open App Settings" in the app dialog to grant permission manually.
- **Duplicate SMS Entries**: The backend enforces `UNIQUE(device_id, external_message_id)` to prevent duplicate records.
