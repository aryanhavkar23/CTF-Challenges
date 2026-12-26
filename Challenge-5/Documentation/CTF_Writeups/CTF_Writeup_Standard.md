# CRM CTF Writeup Standard

This document defines the reusable documentation, screenshot, and verification standard for all five stages of the **CRM** Web Application Security CTF.  
**Reference Implementation:** [Stage_01_SQL_Injection_Writeup.md](Stage_01_Customer_Directory/Stage_01_SQL_Injection_Writeup.md)

---

## 1. Standard Folder Structure

All participant walkthroughs live under `Documentation/CTF_Writeups/` and remain completely separate from `backend/` and `frontend/` source directories:

```text
Documentation/
└── CTF_Writeups/
    ├── CTF_Writeup_Standard.md
    ├── Stage_01_Customer_Directory/
    │   ├── Stage_01_SQL_Injection_Writeup.md
    │   └── screenshots/
    ├── Stage_02_Lead_Portal/
    │   ├── Stage_02_NoSQL_Injection_Writeup.md
    │   └── screenshots/
    ├── Stage_03_Email_Templates/
    │   ├── Stage_03_SSTI_Writeup.md
    │   └── screenshots/
    ├── Stage_04_Report_Generator/
    │   ├── Stage_04_Command_Injection_Writeup.md
    │   └── screenshots/
    └── Stage_05_Employee_Directory/
        ├── Stage_05_LDAP_Injection_Writeup.md
        └── screenshots/
```

---

## 2. Screenshot Naming & Storage Conventions

- Store screenshots **only** inside each stage's `screenshots/` folder.
- Use zero-padded two-digit prefixes and lowercase `snake_case` filenames:
  - `01_login.png` (or initial stage entry)
  - `02_<module_view>.png`
  - `03_<normal_baseline>.png`
  - ...
  - `<NN>_network_request.png`
  - `<NN>_network_response.png`
  - `<NN>_hidden_record_discovery.png` (or target discovery)
  - `<NN>_successful_completion.png`
  - `<NN>_investigation_notes.png`
- Embed every screenshot in Markdown using a **relative path** (`![Alt Text](screenshots/01_login.png)`) followed immediately by a concise caption/explanation.

---

## 3. Required Markdown Section Structure

Every stage writeup must follow this GitHub/VS Code-compatible heading structure:

1. **Title & Metadata** (`# Stage N — <Module>` / `## <Vulnerability> — CTF Solution Walkthrough`, Category, Participant Role, Application Module, Difficulty if defined)
2. **Table of Contents** (clickable internal anchor links matching GitHub heading slugs)
3. **Challenge Overview** (normal CRM behavior, objective, what constitutes server-verified completion)
4. **Prerequisites** (local URL, participant role/account convention without secrets, permitted browser/DevTools)
5. **Step-by-Step Solution** (`### Step N — <Step Name>`)
6. **Testing History Summary** (table of all baseline, failed, exploratory, and successful payloads)
7. **Intended Vulnerability Explained** (why normal inputs work, why probes fail, why the final payload succeeds)
8. **Target / Hidden Record Discovery** (exact successful payload and discovered record details)
9. **Stage Completion Verification** (backend-verified indicator and progression state)
10. **Investigation Notes — Next Clue** (how to open Investigation Notes, exact unlocked clue text, next module)
11. **Lessons Learned** (root cause, why HTTP 200 != completion, secure remediation concepts)
12. **Final Checklist** (Completed, Attempted/Failed, Blocked, Verified Successful)

---

## 4. Step-by-Step Explanation Format

Each step under `## Step-by-Step Solution` must use:

```markdown
### Step N — Step Name

**Objective:** What the participant is trying to establish.

**Action:** Exact UI navigation and input instructions.

**Input:**
```text
<exact input or payload>
```

**Expected observation:** What a successful or unsuccessful response looks like.

**Actual result:** The exact result observed during live testing.

**Explanation:** Why the result matters and what the participant learns.

**Screenshot:**

![Descriptive Alt](screenshots/NN_filename.png)

*Figure N: Concise explanation of what the screenshot shows.*

**Conclusion:** Whether the step succeeded/failed and what comes next.
```

---

## 5. Payload Documentation Format

- Format every payload in fenced code blocks (`sql`, `json`, `text`, etc.) preserving exact spacing, quotes, parentheses, and trailing spaces (e.g., `-- `).
- Never alter a tested payload after the fact; document the exact string submitted.

---

## 6. Request & Response Evidence Requirements

- Include the **HTTP method**, **request path/URL**, **HTTP status code**, and **relevant JSON response fields** (such as `total`, `hidden_record_discovered`, `audit_exposed`, `restricted_record_discovered`, `is_hidden`).
- Do **not** treat `HTTP 200` or broadened visible results alone as proof of stage completion.

---

## 7. Security & Redaction Rules

- **Never** include passwords, JWT bearer tokens, `Authorization` headers, `Cookie` headers, API keys, or `.env` secrets in Markdown text or screenshots.
- Mask passwords in UI login screenshots (`type="password"`) and redact/omit `Authorization` and `Cookie` headers in Network screenshots.
- Do not expose backend-only database credentials or private server configuration.

---

## 8. Completion Verification & Failed-Test Documentation

- Explicitly distinguish:
  - **Normal baseline tests**
  - **Failed / syntax-error tests**
  - **Exploratory / partial-bypass tests** (e.g., broadening visible rows without exposing the hidden target)
  - **Final successful exploitation**
  - **Server-side completion verification**
- If any step or UI view fails or is blocked during live testing, document the exact error, HTTP status, and behavior honestly without fabricating success.

---

## 9. Final Audit Checklist

Before marking a stage writeup complete, verify:

- [ ] Writeup file and `screenshots/` folder match the standard paths.
- [ ] Every referenced screenshot exists and renders in VS Code / GitHub Markdown preview.
- [ ] All relative image paths (`screenshots/...`) and internal TOC links resolve.
- [ ] Documented payloads, counts, and JSON fields match genuine live observations.
- [ ] Zero passwords, JWTs, cookies, or environment secrets appear in text or images.
- [ ] Zero application source files, configurations, or database schemas were modified.
