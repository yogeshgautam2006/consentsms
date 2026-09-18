# ConsentSMS Setup Guide

## Local Development Requirements

- **Python**: 3.11+ (Python 3.14 compatible)
- **Node.js**: v18+ (Node v24 supported)
- **Android Studio**: Jellyfish / Iguana / current stable with Android SDK 34
- **Docker & Docker Compose**: optional for containerized PostgreSQL setup

---

## 1. Backend Setup

```bash
cd consentsms/backend

# Create virtual environment
python -m venv venv
# On Windows:
venv\Scripts\activate
# On Linux/macOS:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Create environment configuration
cp .env.example .env

# Run unit tests
python -m pytest

# Start development server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

---

## 2. Dashboard Setup

```bash
cd consentsms/dashboard

# Install dependencies
npm install

# Build & typecheck
npm run build

# Start dev server
npm run dev
```

Open `http://localhost:5173` in your browser.

---

## 3. Docker Compose Setup (PostgreSQL + Backend + Dashboard)

```bash
cd consentsms/docker
docker-compose up --build
```

---

## 4. Android Client Setup

1. Open `consentsms/android/ConsentSMS` in Android Studio.
2. Allow Gradle sync to complete using JDK 17.
3. Configure target backend URL:
   - For **Android Emulator**: Use `http://10.0.2.2:8000` (points to local host machine).
   - For **Physical Android Device**: Connect phone and workstation to the same Wi-Fi network and set API Base URL to `http://<your-computer-local-ip>:8000`.
4. Build and install the APK on your authorized test phone or emulator.
