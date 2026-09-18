# ConsentSMS REST & WebSocket API Reference

## Authentication Endpoints

### `POST /api/v1/auth/register`
Creates a new user account.

**Request Body:**
```json
{
  "email": "user@example.com",
  "password": "SecurePassword123!"
}
```

### `POST /api/v1/auth/login`
Authenticates a user and returns a JWT access token.

**Response:**
```json
{
  "access_token": "eyJhbGciOi...",
  "token_type": "bearer",
  "user_id": "uuid",
  "email": "user@example.com"
}
```

---

## Device Endpoints

### `POST /api/v1/devices/register`
Registers a mobile device for the authenticated user.

**Headers:** `Authorization: Bearer <user_jwt_token>`

**Request Body:**
```json
{
  "device_name": "Pixel 8 Pro",
  "device_identifier": "hardware_id_123",
  "platform": "Android 14",
  "app_version": "1.0.0"
}
```

**Response:**
```json
{
  "device_id": "uuid",
  "device_token": "devtok_...",
  "device_name": "Pixel 8 Pro",
  "sync_enabled": true
}
```

### `POST /api/v1/devices/{device_id}/heartbeat`
Sends a periodic device status ping.

**Headers:** `X-Device-Token: <device_token>`

### `POST /api/v1/devices/{device_id}/sync-status`
Toggles synchronization state for a device.

**Headers:** `Authorization: Bearer <user_jwt_token>`

**Request Body:**
```json
{
  "sync_enabled": false
}
```

---

## SMS Event Ingestion API

### `POST /api/v1/sms/events`
Uploads a single SMS event from an authorized device.

**Headers:** `X-Device-Token: <device_token>`

**Request Body:**
```json
{
  "external_message_id": "msg_sha256_hash",
  "sender": "+919876543210",
  "body": "Your OTP code is 492015",
  "received_at": "2026-09-17T16:20:00Z"
}
```

**Response:**
```json
{
  "accepted": true,
  "message_id": "uuid",
  "duplicate": false
}
```

---

## WebSocket API

### `GET /ws/devices/{device_id}?token=<user_jwt_token>`
Establishes a real-time WebSocket connection to stream incoming SMS events.

**Broadcast Event Payload:**
```json
{
  "type": "sms.received",
  "device_id": "uuid",
  "message": {
    "id": "uuid",
    "sender": "+919876543210",
    "body": "Your OTP code is 492015",
    "received_at": "2026-09-17T16:20:00Z"
  }
}
```
