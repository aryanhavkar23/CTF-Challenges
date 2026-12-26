# CRM Security CTF — Challenge 5

## Overview

**CRM Security CTF (Challenge 5)** is an educational, multi-stage web application security challenge disguised as a realistic enterprise Customer Relationship Management (CRM) platform.

Participants sign in with a `CTF_PARTICIPANT` account and investigate normal CRM modules—**Customers**, **Leads**, **Email Templates**, **Reports**, and **Employee Directory**—to uncover five chained vulnerabilities, unlock investigation clues sequentially, and submit one final global flag.

---

## Main Features

- Realistic enterprise CRM interface (`React 19` + `Vite` + `React Router` + `Axios`)
- Modular monolith backend (`FastAPI` + `SQLAlchemy 2.0` + `Alembic` + `PostgreSQL`)
- Role-Based Access Control (`ADMIN`, `SALES_MANAGER`, `SALES_REPRESENTATIVE`, `CTF_PARTICIPANT`)
- Per-user sequential stage progression (`ChallengeProgress`) and global completion persistence (`CTFCompletion`)
- Backend-authorized clue system (`GET /api/challenges`) with zero clue or flag leakage in ordinary CRM endpoints or frontend bundles
- Dedicated Stage 4 participant report simulator (`GET /api/challenges/stage4/options`, `POST /api/challenges/stage4/simulate`) preserving management report isolation

---

## Technology Stack

- **Frontend:** React 19, Vite 6 (`@rollup/wasm-node` for Windows compatibility), React Router 7, Axios
- **Backend:** Python 3.11, FastAPI, Uvicorn, SQLAlchemy 2.0 (pure-Python `DISABLE_SQLALCHEMY_CEXT=1`), Alembic, Pydantic v2
- **Database:** PostgreSQL (with least-privilege `injectcrm_ctf` role for Stage 1 column-level isolation)
- **Testing:** Pytest + FastAPI `TestClient` (49 automated tests)

---

## Architecture Overview

- `frontend/` — React + Vite SPA (`http://127.0.0.1:5174`), proxying `/api` to `http://127.0.0.1:8001`
- `backend/` — FastAPI application (`http://127.0.0.1:8001`), services, models, schemas, and `tests/`
- `database/` — Alembic migrations (`0001_initial_schema` → `0003_ctf_completions`) and seed runner
- `scripts/` — PostgreSQL setup (`setup_db.sql`) and column-level permission grants (`grant_ctf_permissions.sql`)
- `Documentation/CTF_Writeups/` — Reusable writeup standard and full participant walkthroughs with 50 verified screenshots

---

## Five-Stage Challenge Flow

1. **Stage 1 — Customer Directory (SQL Injection):** Unsafe SQL string interpolation in customer search (`GET /api/customers/search`) filtered by `is_hidden = FALSE` and scoped to `injectcrm_ctf` column-level `SELECT` privileges.
2. **Stage 2 — Lead Portal (NoSQL Injection):** Simulated JSON filter processor (`POST /api/leads/search`) allowing operator injection (`$ne`, `$eq`, `$contains`, `$in`) on `stage` to bypass the `Closed-Restricted` exclusion.
3. **Stage 3 — Email Template Preview (SSTI):** Custom restricted template expression parser (`POST /api/templates/preview`) exposing an internal audit context key (`internal_audit_token`).
4. **Stage 4 — Report Generator (Simulated Command Injection):** Simulated command-string concatenation in the `quarter` parameter (`POST /api/challenges/stage4/simulate`) allowing `;` or `&&` chaining to invoke `read-audit`.
5. **Stage 5 — Employee Directory (Simulated LDAP Injection):** Unescaped custom LDAP filter parser (`GET /api/directory/search`) allowing balanced filter injection to retrieve the restricted `Security` department profile (`EMP-999`).

### Sequential Progression & Global Flag

- Stage 1 starts unlocked; each stage `N` unlocks only after the backend verifies genuine exploitation of Stage `N - 1` for the authenticated user.
- Completing Stages 1–4 reveals backend-authorized clues in **Investigation Notes** (`/challenges`).
- Solving Stage 5 reveals the single `GLOBAL_FLAG` inside `EMP-999`'s restricted profile, which is verified server-side via `POST /api/challenges/global-flag` using `hmac.compare_digest`.

---

## Setup Instructions (Windows)

### Prerequisites

- Python `3.11`
- Node.js & npm
- PostgreSQL 18 (or compatible PostgreSQL server)

### 1. Environment Configuration

Copy `.env.example` to `.env` and fill in unique local values for `SECRET_KEY`, `DATABASE_URL`, `CTF_SEARCH_DATABASE_URL`, and `GLOBAL_FLAG` (never commit `.env`):

```powershell
copy .env.example .env
```

### 2. Database Setup & Migrations

Run `scripts/setup_db.sql` and `scripts/grant_ctf_permissions.sql` against PostgreSQL using `psql`, then apply Alembic migrations and seed fictional CRM data:

```powershell
cd backend
.\.venv\Scripts\alembic.exe upgrade head
.\.venv\Scripts\python.exe -m database.seeds.seed
```

### 3. Backend Setup (Windows Pure-Python SQLAlchemy)

```powershell
cd backend
py -3.11 -m venv .venv
$env:DISABLE_SQLALCHEMY_CEXT = "1"
.\.venv\Scripts\python.exe -m pip install --no-binary sqlalchemy -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8001
```

### 4. Frontend Setup

```powershell
cd frontend
npm install
npm run dev
```

Open `http://127.0.0.1:5174/` in your browser.

### 5. Running Backend Tests

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```

---

## Participant Account Guidance

Create a dedicated `CTF_PARTICIPANT` account in PostgreSQL using `app.core.security.get_password_hash()` (never store plaintext passwords). Organizers can also test CRM role boundaries with the seeded demo accounts (`admin@example.com`, `manager@example.com`, `rep@example.com`; see `backend/app/services/seed_service.py`).

---

## Documentation & Walkthroughs

- [CTF Writeup Standard](./Documentation/CTF_Writeups/CTF_Writeup_Standard.md)
- [Stage 1 — Customer Directory (SQL Injection)](./Documentation/CTF_Writeups/Stage_01_Customer_Directory/Stage_01_SQL_Injection_Writeup.md)
- [Stage 2 — Lead Portal (NoSQL Injection)](./Documentation/CTF_Writeups/Stage_02_Lead_Portal/Stage_02_NoSQL_Injection_Writeup.md)
- [Stage 3 — Email Template Preview (SSTI)](./Documentation/CTF_Writeups/Stage_03_Email_Template_Preview/Stage_03_SSTI_Writeup.md)
- [Stage 4 — Report Generator (Simulated Command Injection)](./Documentation/CTF_Writeups/Stage_04_Report_Generator/Stage_04_Command_Injection_Writeup.md)
- [Stage 5 — Employee Directory (Simulated LDAP Injection)](./Documentation/CTF_Writeups/Stage_05_Employee_Directory/Stage_05_LDAP_Injection_Writeup.md)

---

## Security Limitations & Simulation Disclaimer

All five vulnerabilities are **educational, self-contained simulations** designed strictly for local CTF learning:
- Stage 1 uses a restricted read-only PostgreSQL role (`injectcrm_ctf`) with column-level `SELECT` on `customers` only and blocks DDL/DML/catalog queries.
- Stage 2 uses an in-memory Python NoSQL-like filter evaluator (no MongoDB).
- Stage 3 uses a custom restricted template parser (no `eval`, `exec`, or Jinja2).
- Stage 4 uses an in-memory simulated command dispatcher (no `os.system`, `subprocess`, or real OS shell execution).
- Stage 5 uses an in-memory custom LDAP filter parser (no real LDAP server or directory connection).
