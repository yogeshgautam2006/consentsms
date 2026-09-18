# ConsentSMS Security & Privacy Guarantees

## Zero-Stealth Policy & Guarantees

ConsentSMS is engineered with strict consent enforcement and explicit transparency. The system complies with the following mandatory security rules:

1. **Never Bypass Android Permissions**: All SMS ingestion relies entirely on standard Android `RECEIVE_SMS` runtime permissions.
2. **Never Hide SMS Collection**: The application presents an explicit consent screen explaining what data is captured before requesting permissions.
3. **Obvious STOP SYNC Control**: The app UI contains a prominent `SYNC STATUS: ON/OFF` banner with an explicit `[STOP SYNC]` button.
4. **No Stealth Techniques**: Stealth mode, hidden app icons, notification interception, root exploits, accessibility service abuse, or permission bypasses are strictly prohibited.
5. **HTTPS Transport Encryption**: All network communication requires HTTPS.
6. **Device Token Hashing**: Device secrets are hashed using HMAC-SHA256 prior to storage in PostgreSQL.
7. **No Plaintext Secrets in APK**: Backend credentials or admin secrets are never compiled into the APK.
8. **Configurable Data Retention**: Automated background tasks purge SMS messages older than `SMS_RETENTION_DAYS` (default 30 days).
9. **Audit Logging**: Structured audit logs track user logins, device registrations, sync status toggles, device revocations, and message deletions.
