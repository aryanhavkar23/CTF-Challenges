# Developer Notes — Phase 0 & Stage 1

## Stage 1 Intentionally Vulnerable Code

- **Endpoint:** `GET /api/customers/search?q=...` ([customers.py](file:///f:/workspace/CTF%20Migration/CTF-Challenge5/backend/app/api/customers.py))
- **Service Function:** `search_customers_vulnerable` in [customer_search_service.py](file:///f:/workspace/CTF%20Migration/CTF-Challenge5/backend/app/services/customer_search_service.py)

### Vulnerability Explanation

`search_customers_vulnerable` constructs a SQL query using Python f-string interpolation directly inside the `WHERE` clause:

```python
sql = (
    "SELECT id, full_name, email, company, phone, status, account_tier, notes, is_hidden, created_at "
    "FROM customers "
    "WHERE is_hidden = FALSE "
    f"AND (full_name ILIKE '%{query}%' OR email ILIKE '%{query}%' OR company ILIKE '%{query}%') "
    "ORDER BY id ASC LIMIT 50"
)
```

Because `query` is not bound as a parameter, SQL syntax characters in `query` can alter the boolean logic of the `WHERE` clause and bypass the `is_hidden = FALSE` filter.

### Isolation & Safety Controls

1. **Least-Privilege PostgreSQL Role:** `ctf_search_engine` connects as `injectcrm_ctf`, which only has `SELECT` on specific columns of `customers` and cannot read `users`, `roles`, or `challenge_flags`, nor write to any table.
2. **Application Safety Guard:** `_validate_ctf_query_safety` rejects stacked queries (`;`), DDL/DML keywords (`DROP`, `DELETE`, `UPDATE`, `INSERT`, etc.), and system catalog references (`pg_catalog`, `information_schema`).
3. **Auth Isolation:** The search endpoint still requires a valid JWT and CRM role.

### Secure Parameterized Alternative

The secure reference implementation `search_customers_secure` is located in the same file ([customer_search_service.py](file:///f:/workspace/CTF%20Migration/CTF-Challenge5/backend/app/services/customer_search_service.py)) and uses SQLAlchemy's parameterized `.ilike()` filter:

```python
pattern = f"%{query}%"
customers = (
    db.query(Customer)
    .filter(
        Customer.is_hidden.is_(False),
        or_(
            Customer.full_name.ilike(pattern),
            Customer.email.ilike(pattern),
            Customer.company.ilike(pattern),
        ),
    )
    .order_by(Customer.id.asc())
    .limit(50)
    .all()
)
```

## Running Automated Tests

```bash
cd backend
.venv\Scripts\python.exe -m pytest
```

---

## Stage 2 Intentionally Vulnerable Code (NoSQL Injection)

- **Endpoint:** `POST /api/leads/search` ([leads.py](file:///f:/workspace/CTF%20Migration/CTF-Challenge5/backend/app/api/leads.py))
- **Service Function:** `search_leads_vulnerable` in [lead_search_service.py](file:///f:/workspace/CTF%20Migration/CTF-Challenge5/backend/app/services/lead_search_service.py)

### Vulnerability Explanation

`search_leads_vulnerable` initializes a default visibility exclusion (`{"stage": {"$ne": "Closed-Restricted"}}`) and merges user-supplied `filters` directly into `query_filter`. Passing an operator object on `stage` (such as `{"stage": {"$ne": "none"}}` or `{"stage": {"$eq": "Closed-Restricted"}}`) overwrites the default exclusion and returns hidden leads.

### Isolation & Safety Controls

- **Whitelisted Fields & Operators:** Only `full_name`, `email`, `company`, `source`, `stage` and operators `$eq`, `$ne`, `$contains`, `$in` are permitted.
- **No MongoDB or Code Execution:** Evaluates fictional `Lead` records in Python without `eval`, JS, or external NoSQL engines.
- **Auth & RBAC:** Enforced via `require_roles(...)`.

### Secure Alternative

`search_leads_secure` in [lead_search_service.py](file:///f:/workspace/CTF%20Migration/CTF-Challenge5/backend/app/services/lead_search_service.py) rejects any non-string filter condition (`dict`, `list`) and applies `Lead.is_hidden.is_(False)` as an immutable database filter.

---

## Stage 3 Intentionally Vulnerable Code (SSTI)

- **Endpoint:** `POST /api/templates/preview` ([templates.py](file:///f:/workspace/CTF%20Migration/CTF-Challenge5/backend/app/api/templates.py))
- **Service Function:** `render_template_vulnerable` in [template_service.py](file:///f:/workspace/CTF%20Migration/CTF-Challenge5/backend/app/services/template_service.py)

### Vulnerability Explanation

`render_template_vulnerable` evaluates `{{ ... }}` expressions using a custom restricted interpreter against a merged context that combines `PUBLIC_RECIPIENT_CONTEXT` with `_INTERNAL_CHALLENGE_CONTEXT`.

### Safety Boundaries

- No `eval()`, `exec()`, or unrestricted Jinja2.
- Attribute traversal (`.`), indexing (`[]`), calls (`()`), dunders (`__`), and block tags (`{% %}`) are rejected with `400`.
- Template length is capped (`200` chars subject, `2000` chars body).

### Secure Alternative

`render_template_secure` in [template_service.py](file:///f:/workspace/CTF%20Migration/CTF-Challenge5/backend/app/services/template_service.py) restricts substitution strictly to exact keys in `PUBLIC_RECIPIENT_CONTEXT` and rejects all expressions.

---

## Stage 4 Intentionally Vulnerable Code (Simulated Command Injection)

- **Endpoint:** `POST /api/reports/generate` ([reports.py](file:///f:/workspace/CTF%20Migration/CTF-Challenge5/backend/app/api/reports.py))
- **Service Function:** `generate_report_vulnerable` in [report_service.py](file:///f:/workspace/CTF%20Migration/CTF-Challenge5/backend/app/services/report_service.py)

### Vulnerability Explanation

`generate_report_vulnerable` builds a simulated command string (`gen-report <type> <quarter>`) and splits on `;` or `&&` to dispatch to a custom in-memory command table (`gen-report`, `list-reports`, `read-audit`). It **never** invokes OS shells, `subprocess`, `os.system`, `eval`, or `exec`.

### Secure Alternative

`generate_report_secure` in [report_service.py](file:///f:/workspace/CTF%20Migration/CTF-Challenge5/backend/app/services/report_service.py) validates `report_type` and `quarter` against strict allowlists (`Q1`–`Q4`) and looks up the report directly without string concatenation.

---

## Stage 5 Intentionally Vulnerable Code (Simulated LDAP Injection)

- **Endpoint:** `GET /api/directory/search?q=...` ([directory.py](file:///f:/workspace/CTF%20Migration/CTF-Challenge5/backend/app/api/directory.py))
- **Service Function:** `search_directory_vulnerable` in [directory_service.py](file:///f:/workspace/CTF%20Migration/CTF-Challenge5/backend/app/services/directory_service.py)

### Vulnerability Explanation

`search_directory_vulnerable` interpolates raw `q` into an LDAP-like filter string (`(|(&(visibility=public)(cn=*<q>*))(&(visibility=public)(mail=*<q>*)))`) and evaluates it with a self-contained in-memory parser. It **never** connects to a real LDAP server or uses `ldap3`.

### Secure Alternative

`search_directory_secure` in [directory_service.py](file:///f:/workspace/CTF%20Migration/CTF-Challenge5/backend/app/services/directory_service.py) escapes all LDAP metacharacters (`\`, `*`, `(`, `)`, `\0`) per RFC 4515 before constructing the filter.
