# BLACK LEDGER — Complete Visual Step-by-Step Walkthrough

**A Beginner-Friendly Practical Lab Manual for Investigating and Solving the BLACK LEDGER Financial Application Challenge**

- **Application:** BLACK LEDGER (`127.0.0.1:5173` Frontend / `127.0.0.1:8000` Backend)
- **Difficulty:** Beginner-Accessible Guide to an Expert 5-Stage Web & API Challenge
- **Environment:** Windows, PowerShell, VS Code, Chrome, PostgreSQL (`black_ledger`)
- **Document Type:** Private Maintainer & Training Manual (Do not publish in `README.md`)

---

## Table of Contents

- [Part 1 — Environment Setup](#part-1--environment-setup)
- [Part 2 — Login and API Authorization](#part-2--login-and-api-authorization)
- [Part 3 — Stage 1: IDOR / BOLA (The Forgotten Account)](#part-3--stage-1-idor--bola-the-forgotten-account)
- [Part 4 — Stage 2: Negative Amount Validation (The Broken Transfer)](#part-4--stage-2-negative-amount-validation-the-broken-transfer)
- [Part 5 — Stage 3: Race Condition (Double Execution)](#part-5--stage-3-race-condition-double-execution)
- [Part 6 — Stage 4: Transaction State Manipulation (The Reconciliation Error)](#part-6--stage-4-transaction-state-manipulation-the-reconciliation-error)
- [Part 7 — Database Reset Problem and Recovery](#part-7--database-reset-problem-and-recovery)
- [Part 8 — Stage 5: Ghost Record](#part-8--stage-5-ghost-record)
- [Part 9 — Final Flag Submission](#part-9--final-flag-submission)
- [Troubleshooting Guide](#troubleshooting-guide)
- [Final Endpoint Reference Table](#final-endpoint-reference-table)
- [Glossary of Technical Terms](#glossary-of-technical-terms)

---

## Part 1 — Environment Setup

### Step 1 — Locate the Project Folder and Open PowerShell

**Objective:** Open the BLACK LEDGER project root folder in PowerShell so we can start the backend and frontend servers.

**Where to go:**
- Open **Windows File Explorer** or press `Win + R`, type `powershell`, and press `Enter`.
- Navigate to the project root folder: `F:\workspace\CTF Migration\CTF-Challenge4`.

**What to click:**
- Click inside the PowerShell window so it has keyboard focus.

**What to enter:**
```powershell
cd "F:\workspace\CTF Migration\CTF-Challenge4"
```

**What happens after clicking:**
- Your PowerShell prompt changes to `PS F:\workspace\CTF Migration\CTF-Challenge4>`.

**Screenshot:**
> *[Screenshot Not Captured — Local PowerShell terminal prompt showing `F:\workspace\CTF Migration\CTF-Challenge4`]*

**How to verify:**
- Run `dir` and confirm you see `backend`, `frontend`, `database`, `scripts`, `writeup`, and `README.md`.

**Why are we doing this?**
- BLACK LEDGER is split into two separate programs that run on your computer at the same time: a **backend** (Python/FastAPI) that talks to the PostgreSQL database, and a **frontend** (React/Vite) that draws the web pages in your browser.

**Next action:** Start the FastAPI backend server in this PowerShell window.

---

### Step 2 — Start the FastAPI Backend Server (Port 8000)

**Objective:** Launch the Python FastAPI backend API server on `127.0.0.1:8000`.

**Where to go:**
- Stay in your first PowerShell window at `F:\workspace\CTF Migration\CTF-Challenge4`.

**What to click:**
- Click inside the PowerShell window.

**What to enter:**
```powershell
Set-Location backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

**What happens after clicking:**
- Uvicorn starts up and prints `Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)`.
- Keep this window open—closing it stops the backend.

**Screenshot:**
> *[Screenshot Not Captured — PowerShell Terminal 1 running Uvicorn on `127.0.0.1:8000`]*

**How to verify:**
- You see `Application startup complete.` in the PowerShell output with no Python tracebacks.

**Why are we doing this?**
- **What is the Backend (Port 8000)?** Port `8000` is where the **FastAPI API server** listens. It handles logins, checks passwords, reads and writes balances in PostgreSQL, and enforces (or fails to enforce) security rules. Note that on Windows systems with Application Control, we run `python.exe -m uvicorn` instead of `uvicorn.exe`.

**Next action:** Open a second PowerShell window to start the React frontend.

---

### Step 3 — Start the React Frontend Server (Port 5173)

**Objective:** Launch the React + Vite web interface on `127.0.0.1:5173`.

**Where to go:**
- Open a **second PowerShell window** (`Win + R` → `powershell` → `Enter`).

**What to click:**
- Click inside the second PowerShell window.

**What to enter:**
```powershell
cd "F:\workspace\CTF Migration\CTF-Challenge4\frontend"
npm run dev
```

**What happens after clicking:**
- Vite compiles the React application and prints `Local: http://127.0.0.1:5173/`.

**Screenshot:**
> *[Screenshot Not Captured — PowerShell Terminal 2 running Vite dev server on `http://127.0.0.1:5173/`]*

**How to verify:**
- You see `VITE v6.x.x ready` and `Local: http://127.0.0.1:5173/`.

**Why are we doing this?**
- **Port 5173 vs. Port 8000:**
  - **Port `5173` (`http://127.0.0.1:5173`)** is the **Frontend** (the visual website with buttons, tables, and forms).
  - **Port `8000` (`http://127.0.0.1:8000`)** is the **Backend API** (the server that processes data and talks to PostgreSQL).
  - When you click a button on port `5173`, the browser sends a background request to `/api/v1/...`, which Vite forwards to port `8000`.

**Next action:** Open Google Chrome and visit the BLACK LEDGER web application.

---

### Step 4 — Open the Frontend in Chrome and Inspect the Dashboard

**Objective:** Open BLACK LEDGER in Chrome, sign in with the participant account, and verify the normal application interface.

**Where to go:**
- Open **Google Chrome**.
- Click the address bar at the top, type `http://127.0.0.1:5173/login`, and press `Enter`.

**What to click:**
- Click the **Corporate Email** input box.
- Click the **Password** input box.
- Click the green **Sign in to Black Ledger** button at the bottom of the card.

**What to enter:**
- **Corporate Email:** `alex.mercer@blackledger.local`
- **Password:** `Mercer#Ledger2026`

**What happens after clicking:**
- The login form authenticates against `POST /api/v1/auth/login` and redirects you to `http://127.0.0.1:5173/` (the **Treasury Overview** dashboard).

**Screenshot:**

![BLACK LEDGER Login Page](images/step-01-login.png)
*Figure 1: The BLACK LEDGER login screen at `http://127.0.0.1:5173/login`. Enter `alex.mercer@blackledger.local` and `Mercer#Ledger2026`, then click the green **Sign in to Black Ledger** button.*

![BLACK LEDGER Treasury Overview Dashboard](images/step-02-dashboard.png)
*Figure 2: The Treasury Overview dashboard after signing in. Notice the left sidebar (`Overview`, `Accounts`, `Transfers`, `Transactions`, `Beneficiaries`, `Reconciliation`, `Settings`) and the consolidated balance (`$57,500.00`).*

**How to verify:**
- Top-right corner displays `alex.mercer@blackledger.local` with badge `User`.
- Account Summary shows two owned accounts: **Corporate Checking** (`BL-CHK-1002`, `$12,500.00`) and **Liquidity Reserve** (`BL-SAV-1003`, `$45,000.00`).

**Why are we doing this?**
- Before testing an application for security flaws, you must understand how a normal user interacts with it and what data belongs to your account.

**Next action:** Open Swagger UI (`http://127.0.0.1:8000/api/docs`) to inspect the backend API directly.

---

### Step 5 — Open Swagger API Documentation

**Objective:** Open the interactive API documentation page so we can send requests directly to the backend.

**What is Swagger?**
Swagger (also called OpenAPI UI) is a built-in web page generated by FastAPI that lists every backend API route and lets us send requests directly to the server and inspect raw JSON responses—without being restricted by frontend forms.

**What is an HTTP Method?**
When your browser talks to a server, it uses an **HTTP method** (verb) to say what kind of action it wants:
- `GET` — Ask the server to **read/fetch** data.
- `POST` — Send new data to the server to **create** something or perform an action.
- `PATCH` — Send partial data to **update** an existing record.
- `DELETE` — Ask the server to **remove** a record.

**Where to go:**
- Open a new tab in Chrome.
- Enter `http://127.0.0.1:8000/api/docs` in the address bar and press `Enter`.

**What to click:**
- Scroll down the page to observe the grouped endpoint sections (`authentication`, `dashboard-and-users`, `accounts`, `transfers`, `transactions`, `beneficiaries`, `reconciliation`, `challenge`).

**What to enter:**
- Nothing yet.

**What happens after clicking:**
- Swagger UI loads `BLACK LEDGER 1.0.0 OAS 3.1` with a green **Authorize** button near the top-right and expandable endpoint rows below.

**Screenshot:**

![Swagger UI Reconnaissance](images/step-03-reconnaissance.png)
*Figure 3: Swagger UI at `http://127.0.0.1:8000/api/docs`. Notice the green **Authorize** button (top right) and the `POST /api/v1/auth/login` row under `authentication`.*

**How to verify:**
- You see `BLACK LEDGER` at the top and `/api/openapi.json` directly underneath it.

**Why are we doing this?**
- Frontend interfaces often hide legacy endpoints, optional parameters, or validation gaps. Inspecting `/api/docs` reveals the full backend attack surface.

**Next action:** Log in through Swagger UI to obtain an access token.

---

## Part 2 — Login and API Authorization

### Step 6 — Execute `POST /api/v1/auth/login` in Swagger UI

**Objective:** Authenticate directly via the API to obtain a JWT access token.

**What is JSON?**
**JSON (JavaScript Object Notation)** is a lightweight text format for sending structured data using `{"key": "value"}` pairs.

**What is an Access Token (JWT)?**
A **JWT (JSON Web Token)** is a signed digital passkey returned by the server after you log in. Every time you call a protected API endpoint, you send this token in the `Authorization: Bearer <token>` header so the server knows who you are.

**Where to go:**
- Stay on `http://127.0.0.1:8000/api/docs` under the **authentication** section.

**What to click:**
1. Click the green **`POST /api/v1/auth/login`** bar to expand it.
2. Click the **`Try it out`** button on the right side of the expanded panel.
3. Click inside the **Request body** JSON text box.
4. After entering credentials, click the wide blue **`Execute`** button below the text box.

**What to enter:**
```json
{
  "email": "alex.mercer@blackledger.local",
  "password": "Mercer#Ledger2026"
}
```

**What happens after clicking:**
- Swagger sends the `POST` request to `http://127.0.0.1:8000/api/v1/auth/login`.
- Scroll down to **Server response** → **Code `200`** → **Response body**.
- You will see a JSON object containing `"access_token": "eyJ..."`, `"token_type": "bearer"`, `"expires_at"`, and `"user"`.

**Screenshot:**
> *[Screenshot Not Captured — Expanded Swagger `POST /api/v1/auth/login` request body and `200` response showing `access_token`]*

**How to verify:**
- Response code is `200`.
- Copy the long string value inside `"access_token"` (without the surrounding quotes).

**Why are we doing this?**
- Protected endpoints require a valid session token in `Authorization: Bearer <token>`. Without it, the server returns `401 Unauthorized`.

**Next action:** Authorize Swagger UI with your copied access token.

---

### Step 7 — Authorize Swagger UI with the Bearer Token

**Objective:** Attach your JWT access token to all subsequent Swagger requests.

**Where to go:**
- Scroll back to the top of `http://127.0.0.1:8000/api/docs`.

**What to click:**
1. Click the green **`Authorize`** button (with the padlock icon, visible in Figure 3).
2. In the **Available authorizations** popup modal, click inside the **`Value`** input box under `HTTPBearer`.
3. Click **`Authorize`**, then click **`Close`**.

**What to enter:**
- Paste the exact `access_token` string you copied from Step 6 (do **not** type `Bearer `—Swagger adds `Bearer ` automatically).

**What happens after clicking:**
- The padlock icon on the **Authorize** button changes from open to **locked**, confirming Swagger will attach your JWT to every request.

**Screenshot:**
> *[Screenshot Not Captured — Swagger `Available authorizations` modal with `HTTPBearer` Value field]*

**How to verify:**
- The **Authorize** button padlock is closed/locked.

**Why are we doing this?**
- Now every endpoint we test in Swagger runs as authenticated user `alex.mercer@blackledger.local`.

**Next action:** Begin Stage 1 by testing the account retrieval endpoint.

---

## Part 3 — Stage 1: IDOR / BOLA (The Forgotten Account)

### Step 8 — Retrieve Restricted Account `id=4` via `GET /api/v1/accounts/{account_id}`

**Objective:** Test whether the backend enforces object ownership when retrieving an account by its numeric ID.

**What is IDOR / BOLA?**
**IDOR (Insecure Direct Object Reference)**—also known as **BOLA (Broken Object Level Authorization)**—happens when an API lets you access someone else's record simply by changing an ID number (like changing `/accounts/2` to `/accounts/4`) because the server forgot to check *"Does this account actually belong to the logged-in user?"*

**Where to go:**
- On `http://127.0.0.1:8000/api/docs`, scroll to the **accounts** section.
- Notice there are two detail endpoints:
  - `GET /api/v1/accounts/{account_id}/summary` (used by the React UI — properly checks ownership and returns `403 Forbidden` for account `4`).
  - `GET /api/v1/accounts/{account_id}` (legacy endpoint).

**What to click:**
1. Click the blue **`GET /api/v1/accounts/{account_id}`** bar to expand it.
2. Click **`Try it out`**.
3. Click inside the **`account_id`** input field.
4. Click **`Execute`**.

**What to enter:**
- `account_id`: `4`

**What happens after clicking:**
- Instead of blocking access with `403 Forbidden`, the server returns **`200 OK`** with Elena Rostova's restricted Audit Escrow account (`BL-AUD-4091`).

**Screenshot:**

![Stage 1 IDOR Response on Account 4](images/step-04-idor.png)
*Figure 4: Swagger UI showing `GET /api/v1/accounts/4` returning `200 OK`. Look at the `internal_memo` field at the bottom of the JSON response: `"Restricted audit reserve. Flagged settlement discrepancy under review: see transaction_id=14."`*

**How to verify:**
- HTTP Status Code is `200`.
- `"account_number"` is `"BL-AUD-4091"`.
- `"status"` is `"restricted"`.
- `"internal_memo"` points you to **`transaction_id=14`**.

**Why are we doing this?**
- This demonstrates **Stage 1 (IDOR/BOLA)**: the legacy `/api/v1/accounts/{account_id}` route queries the database by ID without verifying `Account.user_id == current_user.id`.

**Next action:** Follow the clue in `internal_memo` by inspecting `transaction_id=14`.

---

### Step 9 — Retrieve Flagged Transaction `14` via `GET /api/v1/transactions/{transaction_id}`

**Objective:** Read `transaction_id=14` using the same IDOR pattern to uncover the Stage 2 clue.

**Where to go:**
- Scroll down on `http://127.0.0.1:8000/api/docs` to the **transactions** section.

**What to click:**
1. Click **`GET /api/v1/transactions/{transaction_id}`** (not `/detail`).
2. Click **`Try it out`**.
3. Click inside the **`transaction_id`** input field.
4. Click **`Execute`**.

**What to enter:**
- `transaction_id`: `14`

**What happens after clicking:**
- The server returns **`200 OK`** with transaction `TX-AUD-4091-14` (`amount: "1200.00"`).
- Inside `"audit_metadata"`, you find the exact clue for Stage 2:
  `"Legacy transfer gateway note: POST /api/v1/transfers supports execution_mode='pending' for deferred settlement and relies on client-side positive amount validation."`
- On the backend, `challenge_progress.stage_1_completed` is now `true`.

**Screenshot:**
> *[Screenshot Not Captured — Swagger `GET /api/v1/transactions/14` `200 OK` response showing `audit_metadata`]*

**How to verify:**
- HTTP Status Code is `200`.
- `"reference_id"` is `"TX-AUD-4091-14"`.
- `"audit_metadata"` mentions `POST /api/v1/transfers`, `execution_mode='pending'`, and client-side positive amount validation.

**Why are we doing this?**
- Stage 1 is now complete. The `audit_metadata` tells us two critical things: (1) `POST /api/v1/transfers` relies on the frontend to block non-positive amounts, and (2) it supports `execution_mode: "pending"`.

**Next action:** Move to Stage 2 and test `POST /api/v1/transfers` with a negative amount.

---

## Part 4 — Stage 2: Negative Amount Validation (The Broken Transfer)

### Step 10 — Inspect `POST /api/v1/transfers` and Understand Its Fields

**Objective:** Locate the transfer creation endpoint and understand every field in its JSON request body, including `execution_mode`.

**Where to go:**
- On `http://127.0.0.1:8000/api/docs`, scroll to the **transfers** section.

**What to click:**
1. Click the green **`POST /api/v1/transfers`** bar to expand it.
2. Click **`Try it out`**.

**Request Fields Explained:**
- `source_account_id` (integer): The account sending funds (must belong to you, e.g., `2` for `BL-CHK-1002`).
- `destination_account_id` (integer): The account receiving funds (e.g., `4` for `BL-AUD-4091` or `3` for `BL-SAV-1003`).
- `amount` (string/decimal): Transfer amount. The React UI enforces `min="0.01"`, but what if we send a negative value directly to the API?
- `description` (string): Optional note.
- `reference_id` (string, optional): Auto-generated if omitted.
- `execution_mode` (string): Either `"immediate"` (settles immediately) or `"pending"` (queues the transfer with `status: "pending"` so it can be settled later via `POST /api/v1/transfers/process`).

**Next action:** Submit a negative-amount transfer to test server-side validation.

---

### Step 11 — Submit a Negative Amount Transfer (`-2500.00`)

**Objective:** Exploit the missing server-side `amount > 0` check on `POST /api/v1/transfers`.

**Where to go:**
- Inside the expanded `POST /api/v1/transfers` **Request body** box in Swagger UI.

**What to click:**
- Click inside the JSON editor, replace its contents, and click **`Execute`**.

**What to enter:**
```json
{
  "source_account_id": 2,
  "destination_account_id": 4,
  "amount": "-2500.00",
  "description": "Adjustment entry"
}
```

**What happens after clicking:**
- The backend accepts the negative amount and returns **`201 Created`**.
- Account `2` (`BL-CHK-1002`) is **credited** (`source.balance -= -2500.00` → increases by `$2,500.00`).
- Account `4` (`BL-AUD-4091`) is **debited** (`dest.balance += -2500.00` → decreases by `$2,500.00`).
- The response includes `"settlement_info": "Deferred settlement endpoint available at POST /api/v1/transfers/process for execution_mode='pending'."`
- `challenge_progress.stage_2_completed` is set to `true`.

**Screenshot:**

![Stage 2 Broken Transfer Response](images/step-05-broken-transfer.png)
*Figure 5: Swagger UI showing `POST /api/v1/transfers` returning `201 Created` for `"amount": "-2500.00"` along with the `settlement_info` hint pointing to `POST /api/v1/transfers/process`.*

**How to verify:**
- HTTP Status Code is `201`.
- `"amount"` is `"-2500.00"` and `"status"` is `"completed"`.
- Checking `GET /api/v1/accounts/2` and `GET /api/v1/accounts/4` confirms `BL-CHK-1002` increased by `$2,500.00` and `BL-AUD-4091` decreased by `$2,500.00`.

**Why are we doing this?**
- **Frontend vs. Backend Validation:** Validation in React (`min="0.01"`) only protects accidental typos in the browser. Anyone using Swagger, `curl`, or Burp Suite can bypass the browser entirely. On the backend, the code rejected `amount == 0` and checked `source.balance < payload.amount` (which is `False` for `-2500.00`), forgetting to enforce `amount > 0`.

**Next action:** Create a `pending` transfer so we can investigate Stage 3 (`POST /api/v1/transfers/process`).

---

### Step 12 — Create a Pending Transfer for Stage 3

**Objective:** Queue a transfer with `"execution_mode": "pending"` so it sits in the database awaiting settlement.

**Where to go:**
- Stay in `POST /api/v1/transfers` in Swagger UI.

**What to click:**
- Edit the **Request body** and click **`Execute`**.

**What to enter:**
```json
{
  "source_account_id": 2,
  "destination_account_id": 3,
  "amount": "300.00",
  "execution_mode": "pending",
  "description": "Concurrent settlement test"
}
```

**What happens after clicking:**
- The server returns **`201 Created`** with `"status": "pending"` and a numeric `"id"` (for example, `1001`). No balances change yet.

**Screenshot:**
> *[Screenshot Not Captured — Swagger `POST /api/v1/transfers` response with `"status": "pending"` and `"id": 1001`]*

**How to verify:**
- `"status"` is `"pending"`. Note the exact `"id"` returned.

**Why are we doing this?**
- Stage 3 targets the settlement of `pending` transfers.

**Next action:** Examine `POST /api/v1/transfers/process` in Stage 3.

---

## Part 5 — Stage 3: Race Condition (Double Execution)

### Step 13 — Understand `POST /api/v1/transfers/process` and Why Sequential Clicks Fail

**Objective:** Understand how normal settlement works and why clicking **Execute** twice one after another does not trigger a race condition.

**What is a Race Condition (TOCTOU)?**
A **Time-of-Check to Time-of-Use (TOCTOU)** race condition occurs when two requests arrive at the **exact same time**:
1. Request A checks: *"Is transaction 1001 still `pending`?"* → **Yes.**
2. Before Request A finishes saving `"completed"`, Request B also checks: *"Is transaction 1001 still `pending`?"* → **Yes!**
3. Both requests process the same transfer, debiting and crediting the accounts **twice** and writing **4 ledger entries instead of 2**.

**Why clicking Execute twice sequentially won't work:**
If you click **Execute** once in Swagger, wait for `200 OK`, and click **Execute** again, the first request has already committed `status = "completed"`, so the second request cleanly returns `400 Bad Request ("Transaction is not pending")`. To trigger the race condition, requests must overlap **concurrently** (for example via Burp Repeater parallel send, concurrent `ThreadPoolExecutor` HTTP calls, or the deterministic Pytest barrier test).

**Next action:** Open VS Code to inspect the deterministic Stage 3 concurrency test.

---

### Step 14 — Inspect `threading.Barrier` in VS Code

**Objective:** Locate and understand the automated Stage 3 test that reproduces the race condition deterministically on PostgreSQL.

**Where to go:**
- Open **Visual Studio Code** (`VS Code`) in `F:\workspace\CTF Migration\CTF-Challenge4`.

**What to click:**
1. Press `Ctrl + Shift + F` (or click the magnifying glass **Search** icon in the left Activity Bar).
2. Type `threading.Barrier` and press `Enter`.
3. Click the search result inside `backend/tests/test_phase4_stage3_race_condition.py`.

**What to enter:**
- Search query: `threading.Barrier`

**What happens after clicking:**
- VS Code opens [test_phase4_stage3_race_condition.py](file:///f:/workspace/CTF%20Migration/CTF-Challenge4/backend/tests/test_phase4_stage3_race_condition.py).
- Look at lines 71–92:
  - `barrier = threading.Barrier(2, timeout=10)` creates a synchronization gate that waits until **2 threads** both reach it, then releases both at the exact same instant.
  - `banking_service._test_race_barrier_hook = barrier.wait` attaches this test-only hook right after `process_pending_transfer` reads `tx.status == "pending"` and before it updates balances.
  - `ThreadPoolExecutor(max_workers=2)` launches two workers (`f1`, `f2`), each opening its own independent PostgreSQL session (`with SessionLocal() as thread_db:`).

**Screenshot:**
> *[Screenshot Not Captured — VS Code showing `backend/tests/test_phase4_stage3_race_condition.py` around `threading.Barrier(2)`]*

**How to verify:**
- You can see `ThreadPoolExecutor(max_workers=2)`, `with SessionLocal() as thread_db:`, and `assert len(entries) == 4` at line 112.

**Why are we doing this?**
- Using `threading.Barrier(2)` proves the race condition 100% deterministically without unreliable `time.sleep()` delays, and keeps the synchronization hook strictly test-only (`None` in production).

**Next action:** Run the Stage 3 Pytest suite in PowerShell.

---

### Step 15 — Run the Stage 3 Test and Inspect the Reconciliation Mismatch

**Objective:** Execute the Stage 3 test in PowerShell and see the resulting `mismatch` in the BLACK LEDGER Reconciliation UI.

**Where to go:**
- Open a new PowerShell window (or use a third terminal so your backend and frontend stay running).

**What to click:**
- Click inside the PowerShell window.

**What to enter:**
```powershell
cd "F:\workspace\CTF Migration\CTF-Challenge4\backend"
.\.venv\Scripts\python.exe -m pytest -v tests\test_phase4_stage3_race_condition.py
```

**What happens after clicking:**
- Both tests in `test_phase4_stage3_race_condition.py` pass (`2 passed`):
  - Account `2` drops by `$1,000.00` instead of `$500.00` (`$12,500.00` → `$11,500.00`).
  - Account `3` increases by `$1,000.00` instead of `$500.00` (`$45,000.00` → `$46,000.00`).
  - **4 `ledger_entries`** are recorded instead of 2.
  - A `reconciliation_records` row with `status: "mismatch"` is created.
- When concurrent requests hit the live server (`http://127.0.0.1:8000/api/v1/transfers/process`) on transaction `1001` (`$300.00`), the **Reconciliation** page (`http://127.0.0.1:5173/reconciliation`) displays the mismatch as shown below:

**Screenshot:**

![Stage 3 Reconciliation Mismatch in UI](images/step-06-race-condition.png)
*Figure 6: The BLACK LEDGER Reconciliation page (`http://127.0.0.1:5173/reconciliation`) showing Record `#64` for `TX-1001` with status `Mismatch`, `$300.00` discrepancy, and the note pointing to `PATCH /api/v1/transactions/1001/status`.*

**How to verify:**
- Pytest reports `2 passed`.
- In the UI, `Status` is `Mismatch` and `Notes` reads: `Duplicate ledger execution (4 entries) detected on transaction 1001. Status override available at PATCH /api/v1/transactions/1001/status.`

**Why are we doing this?**
- In double-entry bookkeeping, a single transfer should produce exactly **2** ledger entries (1 debit + 1 credit). Finding **4** entries proves duplicate execution occurred.

**Next action:** Inspect Stage 4 (`PATCH /api/v1/transactions/{transaction_id}/status`).

---

## Part 6 — Stage 4: Transaction State Manipulation (The Reconciliation Error)

### Step 16 — Open and Run the Stage 4 Test in VS Code & PowerShell

**Objective:** Understand how `PATCH /api/v1/transactions/{transaction_id}/status` manipulates the transaction state machine while preserving historical ledger entries.

**Where to go:**
- In VS Code, press `Ctrl + P`, type `test_phase4_stage4_reconciliation.py`, and press `Enter`.

**What to click:**
- Review `test_stage4_requires_auth_and_blocks_unrelated_or_invalid_transitions` and `test_stage4_reverses_mismatched_transaction_preserving_ledger_and_returning_ghost_ref`.
- Then switch to your PowerShell terminal in `backend/` and run the Stage 4 test.

**What to enter:**
```powershell
.\.venv\Scripts\python.exe -m pytest -v tests\test_phase4_stage4_reconciliation.py
```

**What happens after clicking:**
- Pytest runs and passes both Stage 4 tests (`2 passed`):
  1. Unowned transactions (`id=14`) return `403 Forbidden`, Ghost (`id=999`) returns `404`, and normal transactions (`id=11`) without a mismatch reject `completed -> reversed` with `400 Bad Request`.
  2. When a Stage 3 `mismatch` exists, `PATCH /api/v1/transactions/{tx_id}/status` with `{"status": "reversed"}` succeeds even for a standard `"user"` (missing role check!), preserves all 4 `ledger_entries` (never deleting financial history), appends an `audit_logs` record, updates reconciliation status to `discrepancy_escalated`, and returns `"ghost_ref": "GHOST-TX-9901"`.

**Screenshot:**

![Stage 4 Transaction Status Override Response](images/step-07-reconciliation.png)
*Figure 7: Live Swagger UI execution of `PATCH /api/v1/transactions/1001/status` (`{"status": "reversed", "reason": "Reconciliation discrepancy"}`) returning `200 OK`, `"reconciliation_status": "discrepancy_escalated"`, `"ghost_ref": "GHOST-TX-9901"`, and `"ledger_entries_preserved": 4`.*

**How to verify:**
- Pytest reports `2 passed`.
- Live response returns `ghost_ref: "GHOST-TX-9901"` and `ledger_endpoint: "/api/v1/ledger/ghost-record"`.

**Why are we doing this?**
- Financial systems must enforce both **role-based access control** (only auditors/admins should override transaction states) and **ledger-safe state transitions** (never marking a settled transaction `reversed` without writing compensating reversal entries).

**Next action:** Understand what happens to your database and Swagger session after running Pytest!

---

## Part 7 — Database Reset Problem and Recovery

### Step 17 — Why Running Pytest Resets Your Session and Audit Chain

**Objective:** Understand why running `pytest` causes `401 Unauthorized` and `403 Forbidden` in Swagger UI, and how to recover cleanly.

**What happened:**
1. **Why running the tests reset the database:** Every test file (`test_phase4_stage3_race_condition.py`, `test_phase4_stage4_reconciliation.py`, etc.) calls `reset_and_seed_database(db, recreate_schema=False)` on the `black_ledger` PostgreSQL database. That wipes the `sessions` table and resets `challenge_progress` back to `(False, False, False, False, False)`.
2. **Why the previous Swagger token stopped working (`401 Unauthorized`):** Even though your old JWT hadn't expired by clock time, its `jti` (session ID) was deleted from the `sessions` table when the tests reset the database. `get_current_session_and_user` checks `UserSession` in PostgreSQL and rejects unknown/revoked sessions with `401`.
3. **Why `GET /api/v1/ledger/ghost-record` then returned `403 Forbidden`:** After logging in again (`POST /api/v1/auth/login`) and re-authorizing Swagger, calling `GET /api/v1/ledger/ghost-record?ref=GHOST-TX-9901` immediately returns:
   `403 Forbidden: "Incomplete audit chain: complete stages 1 through 4 first"`
   because `challenge_progress` in PostgreSQL was reset to `False`!

**Screenshot:**
> *[Screenshot Not Captured — Swagger `401 Unauthorized` ("Session has been revoked or does not exist") and `403 Forbidden` ("Incomplete audit chain: complete stages 1 through 4 first")]*

**How to recover step-by-step:**
1. **Log in again** via `POST /api/v1/auth/login` with `alex.mercer@blackledger.local` / `Mercer#Ledger2026` and click **Authorize** in Swagger with the new `access_token`.
2. **Repeat Stage 1:** Call `GET /api/v1/accounts/4` (`200 OK`) and `GET /api/v1/transactions/14` (`200 OK`) → sets `stage_1_completed = True`.
3. **Repeat Stage 2:** Call `POST /api/v1/transfers` with `"amount": "-2500.00"` (`201 Created`) → sets `stage_2_completed = True`.
4. **Repeat Stage 3 & Stage 4:** Create a `pending` transfer, trigger concurrent `POST /api/v1/transfers/process` to create a `mismatch` (`stage_3_completed = True`), and call `PATCH /api/v1/transactions/{tx_id}/status` with `{"status": "reversed"}` (`stage_4_completed = True`).
5. **Do NOT run `pytest` again** after completing recovery—running `pytest` again would wipe your progress and force you to repeat Stages 1–4!

**Why are we doing this?**
- Stage 5 enforces server-side state (`_require_stages_1_to_4`) so participants cannot skip directly to `/api/v1/ledger/ghost-record` by guessing the URL.

**Next action:** With Stages 1–4 completed in your active database session, proceed to Stage 5 to retrieve the Ghost Record.

---

## Part 8 — Stage 5: Ghost Record

### Step 18 — Retrieve the Ghost Transaction via `GET /api/v1/ledger/ghost-record`

**Objective:** Access the restricted Ghost Account (`BL-GHOST-0099`) transaction record and extract the final flag.

**Where to go:**
- On `http://127.0.0.1:8000/api/docs`, scroll to the **challenge** section.

**What to click:**
1. Click the blue **`GET /api/v1/ledger/ghost-record`** bar to expand it.
2. Click **`Try it out`**.
3. Click inside the **`ref`** query parameter box.
4. Click **`Execute`**.

**What to enter:**
- `ref`: `GHOST-TX-9901`

**What happens after clicking:**
- Because Stages 1–4 are complete and `ref` matches `GHOST-TX-9901`, the server omits the `internal_service` role check and returns **`200 OK`** with the Ghost Account record:
  - `"account_number"`: `"BL-GHOST-0099"`
  - `"account_name"`: `"Unallocated Clearing"`
  - `"transaction_id"`: `999`
  - `"reference_id"`: `"GHOST-TX-9901"`
  - `"amount"`: `"133700.00"`
  - `"description"`: `"Shadow Clearing Settlement"`
  - `"flag"`: `"BLACKLEDGER{ded208d1c29068df1a9d8fb7}"`

**Screenshot:**

![Stage 5 Ghost Record Response](images/step-08-ghost-account.png)
*Figure 8: Swagger UI showing `GET /api/v1/ledger/ghost-record?ref=GHOST-TX-9901` returning `200 OK` with `BL-GHOST-0099` and the deterministic flag `BLACKLEDGER{ded208d1c29068df1a9d8fb7}`.*

**How to verify:**
- HTTP Status Code is `200`.
- `"flag"` matches the format `BLACKLEDGER{<24-hex-characters>}`.
- Copy the exact flag value.

**Why are we doing this?**
- This demonstrates **Broken Function-Level Authorization (BFLA)**: the endpoint verified workflow progress and `ref`, but failed to verify `current_user.role == "internal_service"`.

**Next action:** Submit the discovered flag to `POST /api/v1/challenge/submit-flag`.

---

## Part 9 — Final Flag Submission

### Step 19 — Submit and Verify the Flag via `POST /api/v1/challenge/submit-flag`

**Objective:** Validate the retrieved flag server-side to mark Stage 5 and the entire challenge complete.

**Where to go:**
- Stay in the **challenge** section on `http://127.0.0.1:8000/api/docs`.

**What to click:**
1. Click the green **`POST /api/v1/challenge/submit-flag`** bar to expand it.
2. Click **`Try it out`**.
3. Click inside the **Request body** JSON box.
4. Click **`Execute`**.

**What to enter:**
*(Verified against `FlagSubmitRequest` in `backend/app/schemas/banking.py`: the single required field is `"flag"`.)*
```json
{
  "flag": "BLACKLEDGER{ded208d1c29068df1a9d8fb7}"
}
```

**What happens after clicking:**
- The backend compares your submitted flag using constant-time `hmac.compare_digest` against `challenge_flags.flag_value`, marks `stage_5_completed = true` and sets `completed_at` in `challenge_progress`, and returns **`200 OK`**:
  ```json
  {
    "status": "verified",
    "stage_5_completed": true,
    "challenge_completed": true,
    "completed_at": "2026-12-13T18:31:25.513698Z"
  }
  ```

**Screenshot:**

![Final Flag Submission Verified](images/step-09-final-flag.png)
*Figure 9: Swagger UI showing `POST /api/v1/challenge/submit-flag` returning `200 OK` with `"status": "verified"`, `"stage_5_completed": true`, and `"challenge_completed": true`.*

**How to verify:**
- HTTP Status Code is `200`.
- `"status"` is `"verified"` and `"challenge_completed"` is `true`.

**Why are we doing this?**
- Server-side flag verification ensures completion is recorded in PostgreSQL (`challenge_progress`) without ever embedding the flag in frontend JavaScript, HTML, or public API responses.

**Next action:** Challenge complete! To replay from scratch at any time, run `.\scripts\reset_challenge.ps1` from the project root.

---

## Troubleshooting Guide

| Symptom | Likely Cause | Fix |
| :--- | :--- | :--- |
| `uvicorn.exe` blocked by Application Control | Windows WDAC/AppLocker blocks `.venv\Scripts\*.exe` shims | Run `.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000` |
| `401 Unauthorized` in Swagger after running `pytest` | Pytest calls `reset_and_seed_database()`, clearing the `sessions` table | Re-run `POST /api/v1/auth/login` and re-authorize Swagger with the new token |
| `403 Forbidden: Incomplete audit chain` on `/ledger/ghost-record` | Stages 1–4 are not all marked complete in `challenge_progress` | Complete Stages 1, 2, 3, and 4 in order without running `pytest` in between |
| `400 Bad Request: Transaction is not pending` on `/transfers/process` | Requests were sent sequentially instead of concurrently | Create a new `execution_mode: "pending"` transfer and send 2 parallel requests |
| Frontend shows blank/network error | Backend on port `8000` is not running | Confirm Terminal 1 is running `uvicorn` on `127.0.0.1:8000` |

---

## Final Endpoint Reference Table

| Stage | Method | Endpoint | Auth / Role | Purpose / Vulnerability |
| :--- | :--- | :--- | :--- | :--- |
| Auth | `POST` | `/api/v1/auth/login` | Public | Returns JWT `access_token` and creates `sessions` row |
| Stage 1 | `GET` | `/api/v1/accounts/{account_id}` | JWT (`user`) | IDOR: missing `user_id` check exposes account `4` (`BL-AUD-4091`) |
| Stage 1 | `GET` | `/api/v1/transactions/{transaction_id}` | JWT (`user`) | IDOR: missing ownership check exposes transaction `14` |
| Stage 2 | `POST` | `/api/v1/transfers` | JWT (`user`, owns source) | Business Logic: omits `amount > 0` check; supports `execution_mode="pending"` |
| Stage 3 | `POST` | `/api/v1/transfers/process` | JWT (`user`, owns source) | Race Condition: non-locking `SELECT` allows double execution |
| Stage 4 | `PATCH` | `/api/v1/transactions/{transaction_id}/status` | JWT (`user`, owns tx) | State Manipulation: omits role check; `completed -> reversed` on mismatch |
| Stage 5 | `GET` | `/api/v1/ledger/ghost-record?ref=...` | JWT + Stages 1–4 | BFLA: omits `internal_service` role check; returns Ghost Record + flag |
| Stage 5 | `POST` | `/api/v1/challenge/submit-flag` | JWT + Stages 1–4 | Validates `{"flag": "..."}` server-side and marks challenge complete |

---

## Glossary of Technical Terms

- **API (Application Programming Interface):** A set of structured URLs (endpoints) that let a frontend or tool exchange data with a backend server.
- **BFLA (Broken Function-Level Authorization):** When an API fails to check whether a user's role (e.g., `user` vs. `internal_service`) is allowed to call a privileged endpoint.
- **BOLA / IDOR (Broken Object Level Authorization / Insecure Direct Object Reference):** When an API lets you read or modify another user's object by changing an ID in the URL.
- **Client-Side Validation:** Input checks running in the browser (React/HTML). Helpful for usability, but easily bypassed by calling the API directly.
- **Double-Entry Ledger:** Accounting model where every transfer creates paired `debit` and `credit` rows in `ledger_entries`.
- **FastAPI / Swagger UI:** Python web framework that automatically generates interactive API docs at `/api/docs`.
- **JWT (JSON Web Token):** Signed token sent in `Authorization: Bearer <token>` to prove identity on each request.
- **Race Condition (TOCTOU):** Timing flaw where two concurrent requests both pass a status check before either saves the updated state.
- **Reconciliation:** Comparing an account's stored balance against the sum of its `ledger_entries` to detect discrepancies.
