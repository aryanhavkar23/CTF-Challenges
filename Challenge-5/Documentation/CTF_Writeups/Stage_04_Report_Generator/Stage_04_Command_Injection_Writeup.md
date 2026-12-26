# Stage 4 — Report Generator
## Simulated Command Injection — CTF Solution Walkthrough

- **Challenge Name:** Report Generator (Stage 4)
- **Challenge Category:** Web Application Security — Simulated Command Injection
- **Participant Role:** `CTF_PARTICIPANT`
- **Application Module:** Reports (`Report Generator`)
- **Difficulty:** Medium

---

## Table of Contents

- [Challenge Overview](#challenge-overview)
- [Prerequisites](#prerequisites)
- [Step-by-Step Solution](#step-by-step-solution)
  - [Step 1 — Sign In to the CRM Application](#step-1--sign-in-to-the-crm-application)
  - [Step 2 — Open the Report Generator](#step-2--open-the-report-generator)
  - [Step 3 — Generate a Normal Q4 Revenue Report](#step-3--generate-a-normal-q4-revenue-report)
  - [Step 4 — Test Ordinary & Invalid Quarter Values](#step-4--test-ordinary--invalid-quarter-values)
  - [Step 5 — Probe Simulated Command Chaining](#step-5--probe-simulated-command-chaining)
  - [Step 6 — Network Request Inspection](#step-6--network-request-inspection)
  - [Step 7 — Exploratory Response Analysis](#step-7--exploratory-response-analysis)
  - [Step 8 — Invoke the Restricted Audit Operation](#step-8--invoke-the-restricted-audit-operation)
  - [Step 9 — Server-Side Completion Verification](#step-9--server-side-completion-verification)
  - [Step 10 — Investigation Notes & Next Clue](#step-10--investigation-notes--next-clue)
- [Testing History Summary](#testing-history-summary)
- [Intended Vulnerability & Safety Boundaries](#intended-vulnerability--safety-boundaries)
- [Hidden Information Discovery](#hidden-information-discovery)
- [Stage Completion Verification](#stage-completion-verification)
- [Investigation Notes — Next Clue](#investigation-notes--next-clue)
- [Impact & Mitigation](#impact--mitigation)
- [Final Checklist](#final-checklist)

---

## Challenge Overview

The Stage 3 clue states: *"The internal template context connects Northstar Logistics and Q4 Enterprise Renewal to Quarterly Revenue Summary (Q4). Investigate the quarter parameter in the Stage 4 Report Generator challenge."*

In **Reports** (`/reports`), `CTF_PARTICIPANT` users interact with a simulated **Report Generator** (`POST /api/challenges/stage4/simulate`) that accepts a `Report Type` and a `Quarter (Q1–Q4)` parameter.

**Objective:**
1. Test how the `quarter` parameter is parsed by the simulated report processor.
2. Discover supported simulated command separators and operations without attempting any real OS command execution.
3. Chain the restricted simulated audit operation to reveal the executive report integrity token and unlock Stage 5.

---

## Prerequisites

- **Application URL:** `http://127.0.0.1:5174/`
- **Account:** `participant_a@example.com` (with Stages 1–3 completed so Stage 4 is unlocked).
- **Navigation:** Click **Reports** in the left sidebar (`/reports`).
- **Permitted Tools:** Web browser and **Developer Tools** (`F12` → **Network** → **Fetch/XHR**).

---

## Step-by-Step Solution

### Step 1 — Sign In to the CRM Application

**Objective:** Authenticate as `CTF_PARTICIPANT` (`participant_a@example.com`).

**Action:** Open `http://127.0.0.1:5174/login`, enter credentials, and click **Sign In**.

**Input:**
```text
Work Email: participant_a@example.com
Password:   [REDACTED]
```

**Expected observation:** Redirects to `/customers`.

**Actual result:** Signed in and redirected to `/customers`.

**Explanation:** Establishes the authenticated participant session.

**Screenshot:**

![CRM Login Page](screenshots/01_login.png)

*Figure 1: CRM Login form with participant email entered and password masked.*

**Conclusion:** Completed. Proceeding to **Reports**.

---

### Step 2 — Open the Report Generator

**Objective:** Open **Reports** (`/reports`) now that Stage 4 is unlocked.

**Action:** Click **Reports** in the left sidebar (`/reports`).

**Input:** None (initial load).

**Expected observation:** Displays **Report Parameters** (`Report Type`, `Quarter (Q1–Q4)`) and **Report Output**.

**Actual result:** Loaded **Report Generator** with **Quarterly Revenue Summary** and `Q4` pre-selected.

**Explanation:** For `CTF_PARTICIPANT`, `/reports` uses the dedicated Stage 4 simulator endpoints (`/api/challenges/stage4/options` and `/api/challenges/stage4/simulate`).

**Screenshot:**

![Report Generator Initial View](screenshots/02_report_generator.png)

*Figure 2: Report Generator view for `CTF_PARTICIPANT`.*

**Conclusion:** Completed. Generating a baseline report next.

---

### Step 3 — Generate a Normal Q4 Revenue Report

**Objective:** Observe normal report generation with `Quarterly Revenue Summary` and `Q4`.

**Action:** Click **Generate Report**.

**Input:**
```text
Report Type: Quarterly Revenue Summary
Quarter:     Q4
```

**Expected observation:** Displays the Q4 Revenue Summary text.

**Actual result:** Output: `Q4 Revenue Summary: $311,000 across 4 enterprise deals (Northstar Logistics, BluePeak Manufacturing, Suncrest Energy, Ironclad Security).` (`HTTP 200`, `audit_exposed: false`).

**Explanation:** Normal `Q4` input executes only `gen-report`.

**Screenshot:**

![Normal Q4 Report](screenshots/03_normal_report.png)

*Figure 3: Normal Q4 Revenue Summary output.*

**Conclusion:** Completed. Testing `quarter` parameter validation next.

---

### Step 4 — Test Ordinary & Invalid Quarter Values

**Objective:** Observe how the backend validates an out-of-range quarter such as `Q5`.

**Action:** Enter `Q5` in **Quarter (Q1–Q4)** and click **Generate Report**.

**Input:**
```text
Quarter: Q5
```

**Expected observation:** Validation error rejecting `Q5`.

**Actual result:** Returned `HTTP 400` with alert: `Invalid quarter 'Q5'. Expected Q1, Q2, Q3, or Q4.`

**Explanation:** Confirms `Q1`–`Q4` are validated per command segment, while leaving open whether command separators (`;`, `&&`) can split the `quarter` string before validation.

**Screenshot:**

![Quarter Parameter Validation](screenshots/04_quarter_parameter.png)

*Figure 4: Entering `Q5` returns `Invalid quarter 'Q5'. Expected Q1, Q2, Q3, or Q4.`*

**Conclusion:** Completed. Testing simulated command separators next.

---

### Step 5 — Probe Simulated Command Chaining

**Objective:** Test whether a simulated command separator (`;`) chains a second simulated operation such as `list-reports`.

**Action:** Enter `Q4; list-reports` in **Quarter (Q1–Q4)** and click **Generate Report**.

**Input:**
```text
Q4; list-reports
```

**Expected observation:** If the backend concatenates `quarter` into a simulated command string and splits on `;` or `&&`, both `gen-report` and `list-reports` will execute.

**Actual result:** Returned `HTTP 200` with two lines of output:
- `Q4 Revenue Summary: $311,000 across 4 enterprise deals ...`
- `Available simulated operations: gen-report <type> <quarter>, list-reports, read-audit`

**Explanation:** The separator `;` chained `list-reports`, revealing the restricted `read-audit` operation. However, `audit_exposed` is still `false`.

**Screenshot:**

![Parameter Command Chaining Probe](screenshots/05_parameter_testing.png)

*Figure 5: `Q4; list-reports` reveals `Available simulated operations: gen-report <type> <quarter>, list-reports, read-audit`.*

**Conclusion:** Completed. Proceeding to inspect Network request/response and invoke `read-audit`.

---

### Step 6 — Network Request Inspection

**Objective:** Inspect the `POST /api/challenges/stage4/simulate` request in Chrome DevTools.

**Action:** Open **Developer Tools** (`F12`) → **Network** → **Fetch/XHR** and inspect the simulation request.

**Input:**
```json
{
  "report_type": "revenue",
  "quarter": "Q4 && read-audit"
}
```

**Expected observation:** `POST /api/challenges/stage4/simulate` returns `200 OK`.

**Actual result:** Observed `POST http://127.0.0.1:5174/api/challenges/stage4/simulate` with `200 OK`. *(Authentication headers omitted for security.)*

**Screenshot:**

![Network Request](screenshots/06_network_request.png)

*Figure 6: Redacted Network view showing `POST /api/challenges/stage4/simulate` and `200 OK`.*

**Conclusion:** Completed.

---

### Step 7 — Exploratory Response Analysis

**Objective:** Confirm that `Q4; list-reports` does not mark Stage 4 completed.

**Action:** Inspect the JSON **Response** for `Q4; list-reports`.

**Actual result:**
- `executed_operations`: `["gen-report", "list-reports"]`
- `audit_exposed`: `false`

**Explanation:** Discovery alone (`list-reports`) does not satisfy Stage 4 verification.

**Screenshot:**

![Exploratory Network Response](screenshots/07_network_response.png)

*Figure 7: JSON response for `Q4; list-reports` showing `audit_exposed: false`.*

**Conclusion:** Completed.

---

### Step 8 — Invoke the Restricted Audit Operation

**Objective:** Chain `read-audit` after `Q4` using `&&` to retrieve the restricted audit integrity token.

**Action:** Enter `Q4 && read-audit` in **Quarter (Q1–Q4)** and click **Generate Report**.

**Input:**
```text
Q4 && read-audit
```

**Expected observation:** Displays the Q4 revenue summary followed by `[RESTRICTED AUDIT LOG]`.

**Actual result:** Output displayed:
`[RESTRICTED AUDIT LOG] Executive report integrity token: AUDIT-INTEGRITY-Q4-REVENUE-EXPANSION`

**Explanation:** Chaining `read-audit` executed the restricted simulated audit operation in segment index `1`.

**Screenshot:**

![Hidden Information Discovery](screenshots/08_hidden_information_discovery.png)

*Figure 8: Report Output exposing `AUDIT-INTEGRITY-Q4-REVENUE-EXPANSION` via `Q4 && read-audit`.*

**Conclusion:** Completed. Restricted audit token discovered.

---

### Step 9 — Server-Side Completion Verification

**Objective:** Confirm via the JSON response that Stage 4 completion was verified by the backend.

**Action:** Inspect the `POST /api/challenges/stage4/simulate` JSON response for `Q4 && read-audit`.

**Actual result:**
- `status`: `200 OK`
- `executed_operations`: `["gen-report", "read-audit"]`
- `audit_exposed`: `true`

**Explanation:** The backend verified that `read-audit` executed from a chained segment (`index >= 1`), `audit_exposed` was `true`, and the secure allowlist implementation rejects `Q4 && read-audit`, recording Stage 4 completion for `participant_a@example.com`.

**Screenshot:**

![Stage 4 Completion Verification](screenshots/09_completion_verification.png)

*Figure 9: Verified `/api/challenges/stage4/simulate` JSON response showing `audit_exposed: true`.*

**Conclusion:** Completed.

---

### Step 10 — Investigation Notes & Next Clue

**Objective:** Check **Investigation Notes** (`/challenges`) for Stage 4 completion and the unlocked Stage 5 clue.

**Action:** Click **Investigation Notes** in the sidebar (`/challenges`).

**Actual result:** Stage 4 is marked **Completed** (`4 / 5`), Stage 5 (**Employee Directory**) is **Active**, and Clue 4 states:
*"The restricted audit operation points toward the restricted Security department profile in Employee Directory."*

**Screenshot:**

![Investigation Notes](screenshots/10_investigation_notes.png)

*Figure 10: Stage 4 marked Completed and Clue 4 unlocked for Employee Directory.*

**Conclusion:** Completed. Ready to investigate **Employee Directory** (`/directory`).

---

## Testing History Summary

| # | `quarter` Input | HTTP Status | `executed_operations` | `audit_exposed` | Observed Outcome |
| :- | :--- | :--- | :--- | :--- | :--- |
| 1 | `Q4` | `200` | `["gen-report"]` | `false` | Normal Q4 Revenue Summary |
| 2 | `Q5` | `400` | — | — | `Invalid quarter 'Q5'. Expected Q1, Q2, Q3, or Q4.` |
| 3 | `Q4; list-reports` | `200` | `["gen-report", "list-reports"]` | `false` | Revealed simulated operations including `read-audit` |
| 4 | `Q4 && read-audit` | `200` | `["gen-report", "read-audit"]` | `true` | Exposed `AUDIT-INTEGRITY-Q4-REVENUE-EXPANSION` |

---

## Intended Vulnerability & Safety Boundaries

- **Simulated interpreter:** This challenge is **100% simulated** in Python (`_run_simulated_command` supports only `gen-report`, `list-reports`, and `read-audit`). No `os.system`, `subprocess`, `shell=True`, `eval`, or operating-system commands are ever executed.
- **Why chaining works:** Concatenating `f"gen-report {rtype} {q_clean}"` and splitting on `;` or `&&` allows a second simulated command segment (`read-audit`) to be dispatched.

---

## Hidden Information Discovery

- **Successful Input:** `Q4 && read-audit`
- **Discovered Value:** `AUDIT-INTEGRITY-Q4-REVENUE-EXPANSION`

---

## Stage Completion Verification

Confirmed via `audit_exposed: true` and `executed_operations: ["gen-report", "read-audit"]` in `POST /api/challenges/stage4/simulate`, plus **Completed** status for Stage 4 on `/challenges`.

---

## Investigation Notes — Next Clue

- **Clue 4:** *"The restricted audit operation points toward the restricted Security department profile in Employee Directory."*
- **Next Module:** **Employee Directory** (`/directory`).

---

## Impact & Mitigation

- **Impact:** Unsafe command string concatenation allows attackers to chain unintended operations.
- **Mitigation:** Never build command strings from user input; use structured arguments and strict allowlist validation (`Q1`–`Q4` only).

---

## Final Checklist

- [x] **Completed:** Signed in as `participant_a@example.com` and opened **Reports**.
- [x] **Completed:** Tested normal `Q4` report, invalid `Q5`, and `Q4; list-reports` discovery.
- [x] **Verified Successful:** `Q4 && read-audit` exposed `AUDIT-INTEGRITY-Q4-REVENUE-EXPANSION` with `audit_exposed: true`.
- [x] **Verified Successful:** Stage 4 marked `Completed` and Stage 5 unlocked on `/challenges`.
- [x] **Verified Successful:** All 10 screenshots captured without secrets, passwords, or tokens.
