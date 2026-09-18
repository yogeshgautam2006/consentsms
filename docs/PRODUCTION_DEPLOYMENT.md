# ConsentSMS Remote Internet Production Deployment Guide

This guide provides step-by-step instructions for deploying the ConsentSMS system (FastAPI backend, PostgreSQL database, React web dashboard, and Caddy reverse proxy) to a remote Linux VPS (Ubuntu 22.04/24.04 LTS) for cellular and external Wi-Fi operation.

---

## 1. Prerequisites and Infrastructure Requirements

- **Linux Server**: 1 VPS running Ubuntu 22.04 or 24.04 LTS (minimum 2 vCPU, 2GB RAM, 20GB SSD).
- **Static IPv4**: A public IPv4 address assigned to the VPS (e.g., `203.0.113.10`).
- **Domain Name**: A registered domain under your control (referred to throughout this guide as `<DOMAIN>`, e.g., `example.com`).
- **DNS Control**: Access to configure `A` records at your DNS registrar or DNS provider (Cloudflare, Route53, Namecheap, etc.).
- **Physical Android Device**: Android 8.0 (API 26) or higher, with an active cellular SIM or external Wi-Fi connection.
- **Local Workstation Tools**: `git`, `ssh`, and JDK 17 with Android SDK for compiling the release APK.

---

## 2. DNS Configuration Checklist

Configure two DNS `A` records pointing to your server's public IP address:

| Type | Hostname / Record | Value / Destination | TTL | Proxy Status |
| :--- | :--- | :--- | :--- | :--- |
| **A** | `api.<DOMAIN>` | `<SERVER_PUBLIC_IPV4>` | Auto / 300s | DNS Only (Gray Cloud if Cloudflare) |
| **A** | `app.<DOMAIN>` | `<SERVER_PUBLIC_IPV4>` | Auto / 300s | DNS Only (Gray Cloud if Cloudflare) |

> [!IMPORTANT]
> If using Cloudflare DNS, set the proxy mode to **DNS Only** (gray cloud) during initial setup so that Caddy can complete Let's Encrypt HTTP-01 / TLS-ALPN-01 ACME challenges without interference.

---

## 3. Firewall and Network Hardening

Connect to your VPS via SSH and configure the Uncomplicated Firewall (`ufw`):

```bash
# Update and install UFW
sudo apt update && sudo apt upgrade -y
sudo apt install -y ufw curl git

# Set default policies
sudo ufw default deny incoming
sudo ufw default allow outgoing

# Allow SSH (Port 22 or custom SSH port)
sudo ufw allow 22/tcp

# Allow HTTP and HTTPS for Caddy
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw allow 443/udp comment 'HTTP/3 (QUIC)'

# Enable firewall
sudo ufw enable
sudo ufw status verbose
```

> [!CAUTION]
> **Never open ports 5432 (PostgreSQL) or 8000 (Backend) to the public Internet.** All application and database communication is isolated within Docker private bridge networks. Only Caddy listens on ports 80 and 443.

---

## 4. VPS Provisioning & Docker Installation

Install the official Docker Engine and Docker Compose plugin:

```bash
# Remove obsolete packages
sudo apt remove -y docker docker-engine docker.io containerd runc

# Add Docker official GPG key
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc

# Add repository to apt sources
echo \
  "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu \
  $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | \
  sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

# Install Docker packages
sudo apt update
sudo apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin

# Add current user to docker group
sudo usermod -aG docker $USER
newgrp docker
```

---

## 5. Repository Setup on VPS

Clone the ConsentSMS repository to `/opt/consentsms`:

```bash
sudo mkdir -p /opt/consentsms
sudo chown -R $USER:$USER /opt/consentsms
cd /opt/consentsms

# Clone repository
git clone <YOUR_GIT_REPOSITORY_URL> .
```

---

## 6. Production Environment Variables Configuration

In `/opt/consentsms/docker`, copy the production template and generate cryptographically secure secrets:

```bash
cd /opt/consentsms/docker
cp .env.production.example .env
```

Generate 32-byte cryptographic keys:
```bash
# Generate DB password
openssl rand -hex 24
# Generate JWT secret
openssl rand -hex 32
# Generate Device Token secret
openssl rand -hex 32
```

Edit `/opt/consentsms/docker/.env` with your actual domain and generated secrets:

```env
# Base domain (Caddy provisions certificates for api.<DOMAIN> and app.<DOMAIN>)
DOMAIN=<DOMAIN>

# Let's Encrypt account email for certificate expiry notices
LETSENCRYPT_EMAIL=admin@<DOMAIN>

# PostgreSQL Configuration
POSTGRES_USER=consentsms_admin
POSTGRES_PASSWORD=<STRONG_RANDOM_DB_PASSWORD>
POSTGRES_DB=consentsms

# Backend Security Settings
ENVIRONMENT=production
JWT_SECRET=<STRONG_RANDOM_JWT_SECRET_32_CHARS>
DEVICE_TOKEN_SECRET=<STRONG_RANDOM_DEVICE_TOKEN_SECRET_32_CHARS>
SMS_RETENTION_DAYS=30
RATE_LIMIT_ENABLED=true

# Strict CORS and Public URLs
CORS_ORIGINS=["https://app.<DOMAIN>"]
VITE_API_BASE_URL=https://api.<DOMAIN>
VITE_WS_BASE_URL=wss://api.<DOMAIN>
```

---

## 7. Starting the Production Stack

Validate the Docker Compose configuration and build all containers:

```bash
# Validate compose file with environment variables
docker compose config

# Build and start all 4 containers in detached mode
docker compose up --build -d
```

Verify that all four containers are running and healthy:
```bash
docker compose ps
```

Expected output:
```text
NAME                   IMAGE              COMMAND                  SERVICE      CREATED         STATUS                   PORTS
consentsms_backend     docker-backend     "uvicorn app.main:ap…"   backend      1 minute ago    Up 1 minute              
consentsms_caddy       caddy:2.8-alpine   "caddy run --config …"   caddy        1 minute ago    Up 1 minute              0.0.0.0:80->80/tcp, 0.0.0.0:443->443/tcp, 0.0.0.0:443->443/udp
consentsms_dashboard   docker-dashboard   "/docker-entrypoint.…"   dashboard    1 minute ago    Up 1 minute              
consentsms_db          postgres:16-alpine "docker-entrypoint.s…"   postgres     1 minute ago    Up 1 minute (healthy)    
```

---

## 8. Verifying Caddy TLS and Health Endpoints

Inspect Caddy logs to confirm successful Let's Encrypt certificate issuance:

```bash
docker compose logs caddy | grep -i "certificate obtained"
```

Verify backend health and API connectivity from your local workstation:
```bash
# Check Backend Health
curl -I https://api.<DOMAIN>/health
# Expected: HTTP/2 200 OK

# Check OpenAPI documentation (or disabled in production)
curl -s -o /dev/null -w "%{http_code}\n" https://api.<DOMAIN>/api/v1/auth/register
# Expected: 422 (Unprocessable Entity - indicates endpoint is reachable and listening)

# Check Dashboard Web App
curl -I https://app.<DOMAIN>
# Expected: HTTP/2 200 OK
```

---

## 9. Building the Production Android APK

On your local development workstation, compile the release or debug APK targeting your production remote backend.

### Option A: Building Debug APK targeting Remote Server
```powershell
# In consentsms/android/ConsentSMS
$env:JAVA_HOME="C:\Users\yoges\.jdks\jdk-17.0.10+7"
.\gradlew.bat assembleDebug -PAPI_BASE_URL="https://api.<DOMAIN>" --no-daemon
```
The resulting APK is generated at:
`consentsms/android/ConsentSMS/app/build/outputs/apk/debug/app-debug.apk`

### Option B: Building Signed Release APK
Generate a release keystore if you do not have one:
```bash
keytool -genkey -v -keystore consentsms-release.jks -keyalg RSA -keysize 2048 -validity 10000 -alias consentsms
```

Build the release APK:
```powershell
$env:JAVA_HOME="C:\Users\yoges\.jdks\jdk-17.0.10+7"
.\gradlew.bat assembleRelease -PAPI_BASE_URL="https://api.<DOMAIN>" --no-daemon
```

---

## 10. Installing APK onto Android Device

Connect your Android phone via USB and enable USB Debugging, or transfer the APK directly:

```bash
adb install -r app/build/outputs/apk/debug/app-debug.apk
```

Ensure the device is disconnected from any local Wi-Fi shared with your development machine and connects via **cellular data (4G/5G)** to guarantee genuine remote Internet routing.

---

## 11. Complete 21-Step Authorized End-to-End Test Protocol

Follow this exact test sequence on the physical Android device and the remote web dashboard:

1. **Dashboard Access**: Open `https://app.<DOMAIN>` in a web browser on your computer.
2. **Account Creation**: Register a new user account (e.g., `owner@<DOMAIN>`).
3. **Dashboard Login**: Log in to access the ConsentSMS Control Center.
4. **Initiate Pairing**: Click **Pair Android Device**. Note the generated 6-digit pairing code and the 5-minute countdown timer.
5. **Launch Android App**: Open **ConsentSMS** on the Android device.
6. **Review Consent Notice**: Read the comprehensive consent disclosure detailing what data is synced, security measures, and revocation rights.
7. **Grant SMS Permission**: Tap **Grant SMS Access**.
8. **Android System Dialog**: When the Android OS prompt appears, tap **Allow** for `RECEIVE_SMS` and `READ_SMS`.
9. **Enter Pairing Code**: Enter the 6-digit code shown on the dashboard into the phone.
10. **Device Connect**: Tap **Connect Device**. Observe successful pairing toast and the transition to the Control Center.
11. **Verify Dashboard Registration**: On `https://app.<DOMAIN>/devices`, confirm the device is listed as **Active** with Sync **ON**.
12. **Live WebSocket Check**: Confirm the green "Live feed connected" status indicator on the dashboard.
13. **Real-Time Incoming SMS Test**: Send an SMS from a third-party phone to the enrolled Android device (e.g., "Test Alert: 482910").
14. **Observe Notification & Ingestion**: The phone shows the incoming SMS. The background `SmsReceiver` enqueues the message in Room DB.
15. **Immediate Cloud Ingestion**: `SmsUploadWorker` pushes the message to `https://api.<DOMAIN>/api/v1/sms/events`.
16. **Live Dashboard Update**: Within 1-2 seconds, the message appears in real-time in the dashboard table without refreshing.
17. **Duplicate Suppression Test**: Re-triggering upload or re-receiving the same SMS ID yields acknowledgment with `duplicate: true`. Outbox count increments correctly without duplicates in the dashboard.
18. **Toggle Sync OFF**: In the dashboard or Android app, toggle **Sync OFF**. Send another SMS. Confirm the message is stored locally in the outbox but is **NOT** synced to the server.
19. **Resume Sync**: Toggle **Sync ON**. Confirm pending outbox items are processed and uploaded.
20. **Revoke Device**: On the dashboard, click **Revoke Device** (or on Android, tap **Revoke Access / Revoke Consent**). Confirm device token is invalidated immediately in PostgreSQL.
21. **Verify Invalidation**: Subsequent sync attempts on the Android phone result in HTTP 401/403, clearing local credentials and halting sync.

---

## 12. Backup and Disaster Recovery

### Automated Database Backups
Create a backup script at `/opt/consentsms/scripts/backup_db.sh`:
```bash
#!/bin/bash
BACKUP_DIR="/opt/consentsms/backups"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
mkdir -p "$BACKUP_DIR"

docker exec consentsms_db pg_dump -U consentsms_admin consentsms | gzip > "$BACKUP_DIR/consentsms_$TIMESTAMP.sql.gz"

# Keep last 14 days of backups
find "$BACKUP_DIR" -type f -name "*.sql.gz" -mtime +14 -delete
```
Make executable and add to crontab:
```bash
chmod +x /opt/consentsms/scripts/backup_db.sh
(crontab -l 2>/dev/null; echo "0 3 * * * /opt/consentsms/scripts/backup_db.sh") | crontab -
```

### Restoring from Backup
```bash
gunzip < /opt/consentsms/backups/consentsms_TIMESTAMP.sql.gz | docker exec -i consentsms_db psql -U consentsms_admin -d consentsms
```

---

## 13. Troubleshooting Common Remote Issues

| Symptom | Probable Cause | Resolution |
| :--- | :--- | :--- |
| **Caddy fails to get TLS cert** | DNS `A` records not resolving or ports 80/443 blocked. | Ensure `A` records point to server IP. Run `sudo ufw allow 80/tcp && sudo ufw allow 443/tcp`. Check logs: `docker compose logs caddy`. |
| **Android shows "Connection Error"** | Phone cannot resolve `api.<DOMAIN>` or HTTPS certificate error. | Open `https://api.<DOMAIN>/health` in phone browser. Verify phone date/time is accurate for TLS validation. |
| **WebSocket disconnects frequently** | Proxy timeout or reverse proxy headers dropped. | Caddy reverse proxy automatically forwards WebSocket headers. Verify no corporate middlebox is terminating WS. |
| **HTTP 429 Too Many Requests** | Exceeded sliding window rate limit (auth or pairing attempts). | Wait 60 seconds before retrying. Rate limits protect against brute-force attacks. |
| **Device revoked but still syncing** | Cached tokens or race condition. | Server immediately invalidates token hash in DB. `SmsUploadWorker` halts on HTTP 401/403. |
