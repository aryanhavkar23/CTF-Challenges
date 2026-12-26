# Stage 3 — Email Template Preview
## Server-Side Template Injection (SSTI) — CTF Solution Walkthrough

- **Challenge Name:** Email Template Preview (Stage 3)
- **Challenge Category:** Web Application Security — Server-Side Template Injection (SSTI)
- **Participant Role:** `CTF_PARTICIPANT`
- **Application Module:** Email Templates (`Email Template Preview`)
- **Difficulty:** Medium

---

## Table of Contents

- [Challenge Overview](#challenge-overview)
- [Prerequisites](#prerequisites)
- [Step-by-Step Solution](#step-by-step-solution)
  - [Step 1 — Sign In to the CRM Application](#step-1--sign-in-to-the-crm-application)
  - [Step 2 — Open Email Template Preview](#step-2--open-email-template-preview)
  - [Step 3 — Select the Q4 Enterprise Renewal Template](#step-3--select-the-q4-enterprise-renewal-template)
  - [Step 4 — Observe Normal Preview Behavior](#step-4--observe-normal-preview-behavior)
  - [Step 5 — Test Template Expressions and Context Discovery](#step-5--test-template-expressions-and-context-discovery)
  - [Step 6 — Network Request Inspection](#step-6--network-request-inspection)
  - [Step 7 — Exploratory Response Analysis](#step-7--exploratory-response-analysis)
  - [Step 8 — Retrieve the Hidden Internal Context Value](#step-8--retrieve-the-hidden-internal-context-value)
  - [Step 9 — Server-Side Completion Verification](#step-9--server-side-completion-verification)
  - [Step 10 — Investigation Notes & Next Clue](#step-10--investigation-notes--next-clue)
- [Testing History Summary](#testing-history-summary)
- [Intended Vulnerability Explained](#intended-vulnerability-explained)
- [Hidden Information Discovery](#hidden-information-discovery)
- [Stage Completion Verification](#stage-completion-verification)
- [Investigation Notes — Next Clue](#investigation-notes--next-clue)
- [Impact, Mitigation & Safety Limitations](#impact-mitigation--safety-limitations)
- [Final Checklist](#final-checklist)

---

## Challenge Overview

The Stage 2 clue states: *"Julian Mercer / Obsidian Ventures points toward the Q4 Enterprise Renewal email template."*

In **Email Templates** (`/templates`), CRM users draft customer outreach emails using `{{ ... }}` placeholders and preview the server-rendered result alongside a **Recipient Context** table (`recipient_name`, `company`, `account_tier`, `sender_name`).

**Objective:**
1. Test how the server-side template renderer evaluates `{{ ... }}` expressions beyond the four visible recipient context fields.
2. Discover the hidden internal context key and retrieve its value without attempting out-of-scope code execution.
3. Verify Stage 3 completion and unlock the next clue.

---

## Prerequisites

- **Application URL:** `http://127.0.0.1:5174/`
- **Account:** `participant_a@example.com` (with Stages 1 and 2 completed so Stage 3 is unlocked).
- **Navigation:** Click **Email Templates** in the left sidebar (`/templates`).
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

**Explanation:** Establishes the authenticated session.

**Screenshot:**

![CRM Login Page](screenshots/01_login.png)

*Figure 1: CRM Login form with participant email entered and password masked.*

**Conclusion:** Completed. Proceeding to **Email Templates**.

---

### Step 2 — Open Email Template Preview

**Objective:** Open the Email Template Preview workspace.

**Action:** Click **Email Templates** in the left sidebar (`/templates`).

**Input:** None (initial load).

**Expected observation:** Displays the **Template Editor** (`Template Preset`, `Subject Line`, `Email Body`), **Recipient Context**, and **Rendered Email Preview**.

**Actual result:** Loaded **Email Template Preview** with the four visible context keys (`RECIPIENT_NAME`, `COMPANY`, `ACCOUNT_TIER`, `SENDER_NAME`).

**Explanation:** The UI shows which public keys are intentionally documented for email outreach.

**Screenshot:**

![Email Template Preview](screenshots/02_email_template_preview.png)

*Figure 2: Initial Email Template Preview page showing the editor and Recipient Context.*

**Conclusion:** Completed. Selecting the target preset next.

---

### Step 3 — Select the Q4 Enterprise Renewal Template

**Objective:** Load the **Q4 Enterprise Renewal** preset referenced in the Stage 2 clue.

**Action:** Ensure **Q4 Enterprise Renewal** is selected in the **Template Preset** dropdown.

**Input:** Preset `Q4 Enterprise Renewal`.

**Expected observation:** Populates the subject (`Quarterly Account Review for {{ company }}`) and body with `{{ ... }}` placeholders.

**Actual result:** Subject and body populated with `{{ company }}`, `{{ recipient_name }}`, `{{ account_tier }}`, and `{{ sender_name }}`.

**Explanation:** Confirms the template engine uses `{{ ... }}` delimiters.

**Screenshot:**

![Template Selection](screenshots/03_template_selection.png)

*Figure 3: Q4 Enterprise Renewal preset loaded in the Template Editor.*

**Conclusion:** Completed. Testing normal preview rendering next.

---

### Step 4 — Observe Normal Preview Behavior

**Objective:** Verify how the server renders ordinary `{{ ... }}` placeholders.

**Action:** Click **Preview Email** without modifying the preset.

**Input:** Default **Q4 Enterprise Renewal** subject and body.

**Expected observation:** Placeholders are replaced with `Liam Thornton`, `Northstar Logistics`, `Enterprise`, and `Jordan Hayes`.

**Actual result:** Rendered `Subject: Quarterly Account Review for Northstar Logistics` and the substituted body (`HTTP 200`, `hidden_value_exposed: false`).

**Explanation:** Confirms normal variable substitution works as expected.

**Screenshot:**

![Normal Email Preview](screenshots/04_normal_preview.png)

*Figure 4: Normal server-rendered preview for Q4 Enterprise Renewal.*

**Conclusion:** Completed. Proceeding to expression testing.

---

### Step 5 — Test Template Expressions and Context Discovery

**Objective:** Test whether the server evaluates arithmetic expressions (`{{ 7*7 }}`) and template introspection tokens (`{{ context_keys }}`).

**Action:** Set **Subject Line** to `Probe {{ 7*7 }}` and **Email Body** to `Available keys: {{ context_keys }}`, then click **Preview Email**.

**Input:**
```text
Subject Line: Probe {{ 7*7 }}
Email Body:   Available keys: {{ context_keys }}
```

**Expected observation:** If the server evaluates expressions instead of only substituting documented keys, `7*7` will render as `49` and `context_keys` may list all available keys.

**Actual result:**
- **Subject:** `Probe 49`
- **Body:** `Available keys: recipient_name, company, account_tier, sender_name, internal_audit_token`

**Explanation:** The server evaluated `7*7` to `49` (confirming expression evaluation / SSTI) and revealed an undocumented internal key: `internal_audit_token`. However, Stage 3 is **not** solved yet because the hidden value itself has not been read.

**Screenshot:**

![Expression Testing](screenshots/05_expression_testing.png)

*Figure 5: `{{ 7*7 }}` evaluates to `49` and `{{ context_keys }}` reveals `internal_audit_token`.*

**Conclusion:** Completed. Proceeding to inspect Network request/response and retrieve `internal_audit_token`.

---

### Step 6 — Network Request Inspection

**Objective:** Inspect the `POST /api/templates/preview` request in Chrome DevTools.

**Action:** Open **Developer Tools** (`F12`) → **Network** → **Fetch/XHR** and inspect the preview request.

**Input:**
```json
{
  "subject": "Q4 Audit Check for {{ company }}",
  "body": "Internal context token: {{ internal_audit_token }}"
}
```

**Expected observation:** `POST /api/templates/preview` returns `200 OK`.

**Actual result:** Observed `POST http://127.0.0.1:5174/api/templates/preview` with `200 OK`. *(Authentication headers omitted for security.)*

**Screenshot:**

![Network Request](screenshots/06_network_request.png)

*Figure 6: Redacted Network view showing `POST /api/templates/preview`, `200 OK`, and request payload.*

**Conclusion:** Completed.

---

### Step 7 — Exploratory Response Analysis

**Objective:** Confirm that harmless probes (`{{ 7*7 }}`, `{{ context_keys }}`) do not trigger Stage 3 completion.

**Action:** Inspect the JSON **Response** for the Step 5 probe request.

**Actual result:**
- `rendered_subject`: `"Probe 49"`
- `rendered_body`: `"Available keys: recipient_name, company, account_tier, sender_name, internal_audit_token"`
- `hidden_value_exposed`: `false`

**Explanation:** `hidden_value_exposed: false` proves the backend distinguishes harmless probing from actual hidden-value disclosure.

**Screenshot:**

![Exploratory Network Response](screenshots/07_network_response.png)

*Figure 7: JSON response for the probe request showing `hidden_value_exposed: false`.*

**Conclusion:** Completed.

---

### Step 8 — Retrieve the Hidden Internal Context Value

**Objective:** Render `{{ internal_audit_token }}` in the Email Body to expose the hidden internal context value.

**Action:** Set **Subject Line** to `Q4 Audit Check for {{ company }}` and **Email Body** to `Internal context token: {{ internal_audit_token }}`, then click **Preview Email**.

**Input:**
```text
Subject Line: Q4 Audit Check for {{ company }}
Email Body:   Internal context token: {{ internal_audit_token }}
```

**Expected observation:** The rendered preview displays the hidden value stored in `internal_audit_token`.

**Actual result:** Rendered:
- **Subject:** `Q4 Audit Check for Northstar Logistics`
- **Body:** `Internal context token: AUDIT-CTX-NORTHSTAR-Q4`

**Explanation:** Because the vulnerable template renderer merges internal server context alongside public recipient data, referencing `{{ internal_audit_token }}` directly exposes `AUDIT-CTX-NORTHSTAR-Q4`.

**Screenshot:**

![Hidden Information Discovery](screenshots/08_hidden_information_discovery.png)

*Figure 8: Rendered Email Preview exposing `AUDIT-CTX-NORTHSTAR-Q4`.*

**Conclusion:** Completed. Hidden internal context value discovered.

---

### Step 9 — Server-Side Completion Verification

**Objective:** Confirm via the JSON response that the backend verified Stage 3 exploitation.

**Action:** Inspect the `POST /api/templates/preview` JSON response for `{{ internal_audit_token }}`.

**Actual result:**
- `status`: `200 OK`
- `rendered_body`: `"Internal context token: AUDIT-CTX-NORTHSTAR-Q4"`
- `hidden_value_exposed`: `true`

**Explanation:** The backend confirmed `AUDIT-CTX-NORTHSTAR-Q4` was exposed and verified that the secure public-only renderer would reject `{{ internal_audit_token }}`, marking Stage 3 completed for `participant_a@example.com`.

**Screenshot:**

![Stage 3 Completion Verification](screenshots/09_completion_verification.png)

*Figure 9: Verified `/api/templates/preview` JSON response showing `hidden_value_exposed: true`.*

**Conclusion:** Completed.

---

### Step 10 — Investigation Notes & Next Clue

**Objective:** Check **Investigation Notes** (`/challenges`) for Stage 3 completion and the unlocked Stage 4 clue.

**Action:** Click **Investigation Notes** in the sidebar (`/challenges`).

**Actual result:** Stage 3 is marked **Completed**, Stage 4 (**Report Generator**) is **Active**, and Clue 3 states:
*"The internal template context connects Northstar Logistics and Q4 Enterprise Renewal to Quarterly Revenue Summary (Q4). Investigate the quarter parameter in the Stage 4 Report Generator challenge."*

**Screenshot:**

![Investigation Notes](screenshots/10_investigation_notes.png)

*Figure 10: Stage 3 marked Completed and Clue 3 unlocked for Report Generator.*

**Conclusion:** Completed. Ready to investigate **Reports** (`/reports`).

---

## Testing History Summary

| # | Subject / Body Input | HTTP Status | `hidden_value_exposed` | Observed Output |
| :- | :--- | :--- | :--- | :--- |
| 1 | Default `Q4 Enterprise Renewal` | `200` | `false` | Public recipient substitution only |
| 2 | `Probe {{ 7*7 }}` / `{{ context_keys }}` | `200` | `false` | `Probe 49` and key list including `internal_audit_token` |
| 3 | `{{ internal_audit_token }}` | `200` | `true` | Exposed `AUDIT-CTX-NORTHSTAR-Q4` |

---

## Intended Vulnerability Explained

- **Normal behavior:** Substitutes only the four public keys (`recipient_name`, `company`, `account_tier`, `sender_name`).
- **Vulnerable behavior:** Evaluates user-controlled `{{ ... }}` expressions (`7*7`, `context_keys`) against a merged context that includes `_INTERNAL_CHALLENGE_CONTEXT` (`internal_audit_token`).
- **Scope & safety:** Uses a custom restricted parser/evaluator rather than `eval`, `exec`, or unrestricted Jinja2; arbitrary Python execution, imports, and filesystem access are blocked.

---

## Hidden Information Discovery

- **Successful Payload:** `{{ internal_audit_token }}`
- **Discovered Value:** `AUDIT-CTX-NORTHSTAR-Q4`

---

## Stage Completion Verification

Confirmed via `hidden_value_exposed: true` in `POST /api/templates/preview` and **Completed** status for Stage 3 on `/challenges`.

---

## Investigation Notes — Next Clue

- **Clue 3:** *"The internal template context connects Northstar Logistics and Q4 Enterprise Renewal to Quarterly Revenue Summary (Q4). Investigate the quarter parameter in the Stage 4 Report Generator challenge."*
- **Next Module:** **Reports** (`/reports` — Report Generator).

---

## Impact, Mitigation & Safety Limitations

- **Impact:** Exposing internal server context keys through user-editable templates leaks confidential operational tokens.
- **Mitigation:** Restrict template rendering to an explicit allowlist of public keys (`PUBLIC_RECIPIENT_CONTEXT`), disable expression evaluation, and never merge internal secrets into template contexts.

---

## Final Checklist

- [x] **Completed:** Signed in as `participant_a@example.com` and opened **Email Templates**.
- [x] **Completed:** Tested **Q4 Enterprise Renewal** normal preview and expression probes (`{{ 7*7 }}`, `{{ context_keys }}`).
- [x] **Verified Successful:** `{{ internal_audit_token }}` exposed `AUDIT-CTX-NORTHSTAR-Q4` with `hidden_value_exposed: true`.
- [x] **Verified Successful:** Stage 3 marked `Completed` and Clue 3 unlocked on `/challenges`.
- [x] **Verified Successful:** All 10 screenshots captured without secrets, passwords, or tokens.
