# Stage 2 — Lead Portal
## NoSQL Injection — CTF Solution Walkthrough

- **Challenge Name:** Lead Portal (Stage 2)
- **Challenge Category:** Web Application Security — NoSQL Injection
- **Participant Role:** `CTF_PARTICIPANT`
- **Application Module:** Leads (`Lead Portal`)
- **Difficulty:** Easy-Medium

---

## Table of Contents

- [Challenge Overview](#challenge-overview)
- [Prerequisites](#prerequisites)
- [Step-by-Step Solution](#step-by-step-solution)
  - [Step 1 — Sign In to the CRM Application](#step-1--sign-in-to-the-crm-application)
  - [Step 2 — Open the Lead Portal](#step-2--open-the-lead-portal)
  - [Step 3 — Baseline Normal Search](#step-3--baseline-normal-search)
  - [Step 4 — Explore JSON Filter Mode](#step-4--explore-json-filter-mode)
  - [Step 5 — Probe Supported Filter Operators](#step-5--probe-supported-filter-operators)
  - [Step 6 — Network Request Inspection](#step-6--network-request-inspection)
  - [Step 7 — Exploratory JSON Response Analysis](#step-7--exploratory-json-response-analysis)
  - [Step 8 — Overwrite the Stage Filter via Operator Injection](#step-8--overwrite-the-stage-filter-via-operator-injection)
  - [Step 9 — Server-Side Completion Verification](#step-9--server-side-completion-verification)
  - [Step 10 — Investigation Notes & Next Clue](#step-10--investigation-notes--next-clue)
- [Testing History Summary](#testing-history-summary)
- [Intended Vulnerability Explained](#intended-vulnerability-explained)
- [Hidden Lead Discovery](#hidden-lead-discovery)
- [Stage Completion Verification](#stage-completion-verification)
- [Investigation Notes — Next Clue](#investigation-notes--next-clue)
- [Lessons Learned](#lessons-learned)
- [Final Checklist](#final-checklist)

---

## Challenge Overview

Following the Stage 1 clue pointing toward **Lead Portal**, the participant opens **Leads** (`/leads`) in the CRM workspace.

Normally, the Lead Portal lists active sales leads and allows filtering by company, stage, or a structured JSON filter object. Confidential executive pipeline records (such as `Closed-Restricted` leads) are excluded from ordinary listings and searches.

**Objective:**
1. Inspect how the Lead Portal processes structured JSON filter objects.
2. Identify supported query operators and discover how the default stage exclusion is enforced.
3. Inject a NoSQL-style operator object on the `stage` field to reveal the hidden confidential lead and unlock the next clue.

---

## Prerequisites

- **Application URL:** `http://127.0.0.1:5174/`
- **Account:** An authorized `CTF_PARTICIPANT` account (`participant_a@example.com`) that has already completed Stage 1 (so Stage 2 is unlocked).
- **Navigation:** Click **Leads** in the left sidebar (`/leads`).
- **Permitted Tools:** Web browser and built-in **Developer Tools** (`F12` → **Network** → **Fetch/XHR**).

---

## Step-by-Step Solution

### Step 1 — Sign In to the CRM Application

**Objective:** Authenticate as a `CTF_PARTICIPANT` with Stage 1 completed.

**Action:** Open `http://127.0.0.1:5174/login`, enter `participant_a@example.com` and your password, and click **Sign In**.

**Input:**
```text
Work Email: participant_a@example.com
Password:   [REDACTED]
```

**Expected observation:** Authentication succeeds and redirects to `/customers`.

**Actual result:** Signed in and redirected to `/customers`.

**Explanation:** Establishes the authenticated participant session required for per-user progression.

**Screenshot:**

![CRM Login Page](screenshots/01_login.png)

*Figure 1: CRM Login form with participant email entered and password masked.*

**Conclusion:** Completed. Proceeding to **Leads**.

---

### Step 2 — Open the Lead Portal

**Objective:** Observe the default Lead Portal view and visible leads.

**Action:** Click **Leads** in the left sidebar (`/leads`).

**Input:** None (initial page load).

**Expected observation:** A search card with **Form Search** and a **Switch to JSON Filter** button, plus a table of active visible leads.

**Actual result:** Displayed **Active Leads (4)**: `Victor Hale` (`Kestrel Aerospace`), `Nora Lindqvist` (`Nordic Grid Systems`), `Tariq Al-Mansoor` (`Crescent Port Authority`), and `Claire Donovan` (`Veridian Labs`).

**Explanation:** Ordinary listing excludes hidden/restricted leads. Notice the **Switch to JSON Filter** toggle, which accepts structured JSON objects.

**Screenshot:**

![Lead Portal Initial View](screenshots/02_lead_portal.png)

*Figure 2: Lead Portal showing 4 active visible leads and the `Switch to JSON Filter` button.*

**Conclusion:** Completed. Ready to test normal search behavior.

---

### Step 3 — Baseline Normal Search

**Objective:** Verify normal scalar search behavior in Form Search mode.

**Action:** Enter `Kestrel` into **Filter by company** and click **Search**.

**Input:**
```text
Filter by company: Kestrel
```

**Expected observation:** Returns the matching visible lead (`Kestrel Aerospace`).

**Actual result:** Returned `1` record: `Victor Hale` (`Kestrel Aerospace`, `Proposal`, `$85,000`).

**Explanation:** Normal string filtering performs a case-insensitive substring match.

**Screenshot:**

![Normal Lead Search](screenshots/03_normal_search.png)

*Figure 3: Searching `Kestrel` in Form Search mode returns 1 visible lead.*

**Conclusion:** Completed. Proceeding to JSON Filter exploration.

---

### Step 4 — Explore JSON Filter Mode

**Objective:** Test whether a direct scalar search in JSON Filter mode reveals any hidden lead from `Obsidian`.

**Action:** Click **Switch to JSON Filter**, enter `{"company": "Obsidian"}`, and click **Run Filter Query**.

**Input:**
```json
{
  "company": "Obsidian"
}
```

**Expected observation:** If a server-side filter is excluding restricted leads, a plain company search will still return `0` records.

**Actual result:** Returned `0` matching lead records (`HTTP 200`, `total: 0`, `hidden_record_discovered: false`).

**Explanation:** Even though we know from Stage 1's clue to look for an executive pipeline record, a direct scalar filter cannot bypass the server's default `Closed-Restricted` stage exclusion.

**Screenshot:**

![JSON Filter Exploration](screenshots/04_filter_exploration.png)

*Figure 4: Scalar JSON filter `{"company": "Obsidian"}` returns 0 records.*

**Conclusion:** Completed. Proceeding to operator probing.

---

### Step 5 — Probe Supported Filter Operators

**Objective:** Test whether the JSON filter processor accepts NoSQL-style operator objects (`$...`) and observe how unsupported operators are handled.

**Action:** Enter `{"stage": {"$regex": ".*"}}` in the JSON Filter box and click **Run Filter Query**.

**Input:**
```json
{
  "stage": {"$regex": ".*"}
}
```

**Expected observation:** If the backend validates an allowlist of operators, an unsupported operator may return an informative validation error.

**Actual result:** Returned `HTTP 400` with the alert:
`Unsupported operator: '$regex'. Allowed: $contains, $eq, $in, $ne.`

**Explanation:** The error message confirms two critical facts:
1. The backend parses dictionary values as NoSQL-style operator expressions (`$contains`, `$eq`, `$in`, `$ne`).
2. `stage` is an allowed filter field, and passing an operator object on `stage` may overwrite the default `stage != Closed-Restricted` constraint.

**Screenshot:**

![Operator Injection Testing](screenshots/05_injection_testing.png)

*Figure 5: Probing `$regex` returns HTTP `400` and reveals allowed operators `$contains, $eq, $in, $ne`.*

**Conclusion:** Completed. Proceeding to construct a valid `$ne` operator injection on `stage`.

---

### Step 6 — Network Request Inspection

**Objective:** Inspect the `POST /api/leads/search` request sent when submitting a NoSQL operator payload.

**Action:** Open Chrome Developer Tools (`F12`), select **Network** → **Fetch/XHR**, submit `{"stage": {"$ne": "none"}}`, and inspect the request headers and payload.

**Input:**
```json
{
  "filters": {
    "stage": {
      "$ne": "none"
    }
  }
}
```

**Expected observation:** `POST /api/leads/search` returns `200 OK` with the JSON filter object in the request body.

**Actual result:** Observed `POST http://127.0.0.1:5174/api/leads/search` returning `200 OK`. *(Authentication headers omitted for security.)*

**Screenshot:**

![Network Request](screenshots/06_network_request.png)

*Figure 6: Redacted Network view showing `POST /api/leads/search`, `200 OK`, and the operator payload.*

**Conclusion:** Completed. Comparing exploratory vs. exploit JSON responses next.

---

### Step 7 — Exploratory JSON Response Analysis

**Objective:** Confirm how the backend reports non-exploited responses compared to successful exploitation.

**Action:** Inspect the JSON **Response** for the earlier exploratory query `{"company": "Obsidian"}`.

**Actual result:**
- `applied_filter_keys`: `["company"]`
- `total`: `0`
- `hidden_record_discovered`: `false`
- `results`: `[]`

**Explanation:** Receiving `HTTP 200` with `hidden_record_discovered: false` confirms no hidden lead was exposed by the scalar filter.

**Screenshot:**

![Exploratory JSON Response](screenshots/07_network_response.png)

*Figure 7: JSON response for `{"company": "Obsidian"}` showing `total: 0` and `hidden_record_discovered: false`.*

**Conclusion:** Completed. Proceeding to verify the hidden lead in the UI.

---

### Step 8 — Overwrite the Stage Filter via Operator Injection

**Objective:** Overwrite the server's default stage exclusion filter using `{"stage": {"$ne": "none"}}` to expose the confidential lead.

**Action:** Enter `{"stage": {"$ne": "none"}}` in the JSON Filter box and click **Run Filter Query**.

**Input:**
```json
{
  "stage": {"$ne": "none"}
}
```

**Expected observation:** All leads whose `stage` is not `"none"`—including `Closed-Restricted`—are returned in the results table.

**Actual result:** Returned `5` leads, including row `5` highlighted in yellow:
- **Lead Name:** `Julian Mercer (Confidential)`
- **Company:** `Obsidian Ventures`
- **Email:** `j.mercer@obsidian-ventures.example`
- **Source:** `Executive Referral`
- **Stage:** `Closed-Restricted`
- **Est. Value:** `$950,000`
- **Notes:** `Confidential acquisition pipeline. Obsidian Ventures executive deal linked to Q4 Enterprise Renewal.`

**Explanation:** Because the backend merges user-supplied `filters` keys directly over its base `{"stage": {"$ne": "Closed-Restricted"}}` dictionary, supplying a `stage` operator object replaces the exclusion constraint.

**Screenshot:**

![Hidden Lead Discovery](screenshots/08_hidden_lead_discovery.png)

*Figure 8: Lead Portal results showing row 5 — `Julian Mercer (Confidential)` at `Obsidian Ventures`.*

**Conclusion:** Completed. Target lead discovered.

---

### Step 9 — Server-Side Completion Verification

**Objective:** Confirm via the JSON response that the backend verified Stage 2 completion.

**Action:** Inspect the `POST /api/leads/search` JSON response for `{"filters": {"stage": {"$ne": "none"}}}`.

**Actual result:**
- `status`: `200 OK`
- `applied_filter_keys`: `["stage"]`
- `total`: `5`
- `hidden_record_discovered`: `true`
- Row `5` (`Julian Mercer (Confidential)`) has `"is_hidden": true`.

**Explanation:** The backend checks both that a hidden lead (`is_hidden: true`) was returned and that `filters["stage"]` was a `dict` operator rejected by the secure scalar-only implementation, then marks Stage 2 completed for `participant_a@example.com`.

**Screenshot:**

![Stage 2 Completion Verification](screenshots/09_completion_verification.png)

*Figure 9: Verified `/api/leads/search` JSON response showing `total: 5` and `hidden_record_discovered: true`.*

**Conclusion:** Completed. Stage 2 completion verified.

---

### Step 10 — Investigation Notes & Next Clue

**Objective:** Retrieve the newly unlocked clue pointing to Stage 3.

**Action:** Click **Investigation Notes** in the left sidebar (`/challenges`).

**Actual result:** Stage 2 is marked **Completed**, Stage 3 is **Active**, and the newly unlocked Clue 2 states:
- **Next Destination:** `Email Template Preview` (Stage 3)
- **Clue Text:** *"Julian Mercer / Obsidian Ventures points toward the Q4 Enterprise Renewal email template."*

**Screenshot:**

![Investigation Notes](screenshots/10_investigation_notes.png)

*Figure 10: Unlocked Clue 2 pointing toward Email Template Preview (`Q4 Enterprise Renewal`).*

**Conclusion:** Completed. Ready to investigate **Email Templates** (`/templates`).

---

## Testing History Summary

| # | Input / Filter | HTTP Status | `total` | `hidden_record_discovered` | Observed Outcome |
| :- | :--- | :--- | :--- | :--- | :--- |
| 1 | `company: "Kestrel"` (Form) | `200` | `1` | `false` | 1 visible lead (`Kestrel Aerospace`) |
| 2 | `{"company": "Obsidian"}` | `200` | `0` | `false` | Blocked by default `stage` exclusion |
| 3 | `{"stage": {"$regex": ".*"}}` | `400` | — | — | Revealed allowed operators: `$contains, $eq, $in, $ne` |
| 4 | `{"stage": {"$ne": "none"}}` | `200` | `5` | `true` | Exposed **Julian Mercer (Confidential)** (`Obsidian Ventures`) |

---

## Intended Vulnerability Explained

1. **Base exclusion:** The vulnerable lead search initializes `query_filter = {"stage": {"$ne": "Closed-Restricted"}}`.
2. **Unsafe merge:** User-supplied keys from `payload.filters` overwrite keys in `query_filter` directly.
3. **Why scalar queries fail:** Searching `{"company": "Obsidian"}` adds `"company"` without touching `"stage"`, so `Closed-Restricted` remains excluded.
4. **Why operator injection succeeds:** Passing `{"stage": {"$ne": "none"}}` overwrites `query_filter["stage"]` with a permissive operator, exposing `Julian Mercer (Confidential)`.

---

## Hidden Lead Discovery

- **Successful Payload:**
```json
{
  "stage": {"$ne": "none"}
}
```
- **Discovered Record:**
  - **Lead Name:** `Julian Mercer (Confidential)`
  - **Company:** `Obsidian Ventures`
  - **Stage:** `Closed-Restricted` (`is_hidden: true`)
  - **Notes:** `Confidential acquisition pipeline. Obsidian Ventures executive deal linked to Q4 Enterprise Renewal.`

---

## Stage Completion Verification

The backend sets `"hidden_record_discovered": true` and confirms via differential verification that `filters["stage"]` is a dictionary operator rejected by the secure scalar-only `search_leads_secure` implementation before marking Stage 2 completed in `GET /api/challenges`.

---

## Investigation Notes — Next Clue

1. Open **Investigation Notes** (`/challenges`).
2. **Clue text:** *"Julian Mercer / Obsidian Ventures points toward the Q4 Enterprise Renewal email template."*
3. **Next module:** **Email Templates** (`/templates` — Email Template Preview).

---

## Lessons Learned

- Never merge untrusted JSON filter dictionaries directly into query objects over server-side security constraints.
- Enforce strict scalar types (e.g., `str` instead of `Any` / `dict`) on user-facing search inputs.
- Apply visibility constraints (`is_hidden == False`) as immutable server-side predicates that user input cannot override.

---

## Final Checklist

- [x] **Completed:** Signed in as `CTF_PARTICIPANT` (`participant_a@example.com`).
- [x] **Completed:** Tested normal search (`Kestrel`) and exploratory scalar JSON filter (`{"company": "Obsidian"}`).
- [x] **Attempted (Expected Validation Error):** `{"stage": {"$regex": ".*"}}` returned HTTP `400` revealing allowed operators.
- [x] **Verified Successful:** `{"stage": {"$ne": "none"}}` exposed `Julian Mercer (Confidential)` (`Obsidian Ventures`) with `hidden_record_discovered: true`.
- [x] **Verified Successful:** Stage 2 marked `Completed` and Clue 2 unlocked on `/challenges`.
- [x] **Verified Successful:** All 10 screenshots captured cleanly without credentials, cookies, or JWT tokens.
