# BLACK LEDGER

> Every transaction leaves a trace. Some traces shouldn't exist.

**BLACK LEDGER** is a standalone, locally hosted simulated financial management web application built for cybersecurity learning and penetration testing practice.

---

## Security & Local Isolation Notice

- This application is designed **exclusively for local, isolated execution** (`127.0.0.1`).
- **Do not** expose either the backend or frontend to the public internet or untrusted networks.
- **Do not** connect real banking services, real payment processors, or real personal/financial data.
- All identities, accounts, balances, and transactions in this application are entirely fictional and simulated.
- The application uses a dedicated, isolated PostgreSQL database (`black_ledger`) and role (`black_ledger_user`).

---

## Technology Stack

- **Frontend:** React, Vite, React Router, CSS
- **Backend:** Python, FastAPI, SQLAlchemy, Pydantic, PyJWT, bcrypt
- **Database:** PostgreSQL
- **Testing:** Pytest, FastAPI TestClient

---

## Prerequisites (Windows / PowerShell)

- Python 3.11+ (verified on Python 3.14.4)
- Node.js 20+ & npm (verified on Node v24.18.0 / npm 11.16.0)
- PostgreSQL 16+ (verified on PostgreSQL 18.4, running locally on `127.0.0.1:5432`)

---

## Environment Configuration

1. Copy `.env.example` to `.env` in the repository root:
   ```powershell
   Copy-Item .env.example .env
   ```
2. Update `.env` with strong local values for `SECRET_KEY` and `POSTGRES_PASSWORD` (keep `APP_HOST=127.0.0.1` and `POSTGRES_HOST=127.0.0.1`).

---

## Installation & Database Setup

1. **Create and activate the Python virtual environment & install backend dependencies:**
   ```powershell
   python -m venv backend\.venv
   .\backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
   ```
2. **Initialize the PostgreSQL database (`black_ledger`), role (`black_ledger_user`), schema, and seed data:**
   ```powershell
   .\scripts\setup.ps1
   ```
   *(You will be prompted interactively by `psql` for your local `postgres` superuser password.)*
3. **Install frontend dependencies:**
   ```powershell
   Set-Location frontend
   npm install
   Set-Location ..
   ```

---

## Running the Application

Open two PowerShell terminals from the project root:

**Terminal 1 — Backend (FastAPI on `http://127.0.0.1:8000`):**
```powershell
Set-Location backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

**Terminal 2 — Frontend (Vite on `http://127.0.0.1:5173`):**
```powershell
Set-Location frontend
npm run dev
```

Access the application in your browser at: **http://127.0.0.1:5173**

---

## Participant Credentials

Use the following fictional participant account to sign in and begin your investigation:

- **Email:** `alex.mercer@blackledger.local`
- **Password:** `Mercer#Ledger2026`

---

## Running Automated Tests

From the `backend/` directory:
```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

---

## Resetting the Challenge Database

To restore all fictional users, accounts, balances, transactions, and challenge progress back to the initial state:
```powershell
.\scripts\reset_challenge.ps1
```
