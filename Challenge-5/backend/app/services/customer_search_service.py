import re
from typing import List, Optional

from fastapi import HTTPException, status
from sqlalchemy import or_, text
from sqlalchemy.orm import Session

from app.models.customer import Customer
from app.schemas.customer import CustomerOut

# Safety guard to keep Stage 1 strictly educational and isolated:
# - No stacked queries (semicolon followed by another statement)
# - No PostgreSQL system catalogs or information_schema
# - No DDL/DML destructive operations
FORBIDDEN_PATTERN = re.compile(
    r"(;\s*\S|\b(drop|delete|update|insert|alter|truncate|create|grant|revoke|copy|execute|pg_catalog|information_schema|pg_sleep|pg_read_file|lo_import|lo_export)\b)",
    re.IGNORECASE,
)


def _validate_ctf_query_safety(raw_query: str) -> None:
    """Reject destructive SQL, stacked statements, and system catalog probing."""
    if FORBIDDEN_PATTERN.search(raw_query):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Query blocked by safety policy: destructive operations, stacked queries, and system catalog access are prohibited.",
        )


def search_customers_vulnerable(
    ctf_db: Session,
    query: str,
    assigned_rep_id: Optional[int] = None,
) -> List[CustomerOut]:
    """
    STAGE 1 INTENTIONALLY VULNERABLE CUSTOMER SEARCH.

    Vulnerability: SQL Injection via string interpolation in the inner WHERE clause.
    Isolation:
      - Uses the restricted `injectcrm_ctf` PostgreSQL role (SELECT-only on approved `customers` columns).
      - Protected by `_validate_ctf_query_safety` against stacked queries, DDL/DML, and system catalogs.
      - Enforces `assigned_rep_id` outside the user-controlled SQL fragment (both in an outer
        parameterized query and as defense-in-depth row filtering) so SQLi cannot bypass rep isolation.
    """
    _validate_ctf_query_safety(query)

    # INTENTIONALLY VULNERABLE: direct string interpolation into inner SQL WHERE clause
    inner_sql = (
        "SELECT id, full_name, email, company, phone, status, account_tier, notes, is_hidden, assigned_rep_id, created_at\n"
        "FROM customers\n"
        "WHERE is_hidden = FALSE\n"
        f"AND (full_name ILIKE '%{query}%' OR email ILIKE '%{query}%' OR company ILIKE '%{query}%')\n"
    )
    where_rep = "WHERE assigned_rep_id = :assigned_rep_id\n" if assigned_rep_id is not None else ""
    outer_sql = (
        "SELECT id, full_name, email, company, phone, status, account_tier, notes, is_hidden, assigned_rep_id, created_at\n"
        f"FROM (\n{inner_sql}) AS scoped_customers\n"
        f"{where_rep}"
        "ORDER BY id ASC LIMIT 50"
    )
    params = {"assigned_rep_id": assigned_rep_id} if assigned_rep_id is not None else {}

    try:
        rows = ctf_db.execute(text(outer_sql), params).mappings().all()
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Database query syntax error: {str(exc.__class__.__name__)}",
        ) from exc

    results: List[CustomerOut] = []
    for row in rows:
        if assigned_rep_id is not None and row.get("assigned_rep_id") != assigned_rep_id:
            continue
        row_dict = {k: v for k, v in dict(row).items() if k != "assigned_rep_id"}
        results.append(CustomerOut(**row_dict))
    return results


def search_customers_secure(
    db: Session,
    query: str,
    assigned_rep_id: Optional[int] = None,
) -> List[CustomerOut]:
    """
    SECURE REFERENCE IMPLEMENTATION (Parameterized ORM Query).

    Demonstrates how customer search should be implemented in production:
    user input is passed as bound parameters, preventing SQL syntax injection,
    and representative assignment is enforced via parameterized filtering.
    """
    pattern = f"%{query}%"
    stmt = db.query(Customer).filter(
        Customer.is_hidden.is_(False),
        or_(
            Customer.full_name.ilike(pattern),
            Customer.email.ilike(pattern),
            Customer.company.ilike(pattern),
        ),
    )
    if assigned_rep_id is not None:
        stmt = stmt.filter(Customer.assigned_rep_id == assigned_rep_id)
    customers = stmt.order_by(Customer.id.asc()).limit(50).all()
    return [CustomerOut.model_validate(c) for c in customers]
