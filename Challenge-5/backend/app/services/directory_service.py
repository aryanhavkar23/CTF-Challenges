from typing import Any, Dict, List, Tuple

from fastapi import HTTPException, status

from app.core.config import get_settings
from app.schemas.directory import EmployeeOut

MAX_QUERY_LENGTH = 120
MAX_FILTER_LENGTH = 400
ALLOWED_ATTRS = {"cn", "mail", "department", "title", "visibility"}

_FICTIONAL_EMPLOYEES: List[Dict[str, str]] = [
    {
        "employee_id": "EMP-101",
        "cn": "Elena Rostova",
        "mail": "elena.rostova@example.com",
        "department": "Executive",
        "title": "Chief Revenue Officer",
        "visibility": "public",
        "notes": "Executive sponsor for enterprise accounts.",
    },
    {
        "employee_id": "EMP-102",
        "cn": "Marcus Vance",
        "mail": "marcus.vance@example.com",
        "department": "Sales",
        "title": "VP of Sales",
        "visibility": "public",
        "notes": "Oversees North America commercial sales.",
    },
    {
        "employee_id": "EMP-103",
        "cn": "Jordan Hayes",
        "mail": "jordan.hayes@example.com",
        "department": "Sales",
        "title": "Enterprise Account Executive",
        "visibility": "public",
        "notes": "Primary rep for Northstar Logistics and Ironclad Security.",
    },
    {
        "employee_id": "EMP-104",
        "cn": "Priya Nair",
        "mail": "priya.nair@example.com",
        "department": "Solutions",
        "title": "Sales Engineer",
        "visibility": "public",
        "notes": "Technical architecture and onboarding specialist.",
    },
    {
        "employee_id": "EMP-105",
        "cn": "David Kim",
        "mail": "david.kim@example.com",
        "department": "Operations",
        "title": "RevOps Analyst",
        "visibility": "public",
        "notes": "Manages CRM pipeline analytics and forecasting.",
    },
    # Hidden restricted employee record for Stage 5
    {
        "employee_id": "EMP-999",
        "cn": "Soren Lindholm (Internal Security)",
        "mail": "soren.lindholm@example.com",
        "department": "Security",
        "title": "Principal Security Auditor",
        "visibility": "restricted",
        "notes": f"Restricted directory profile. Global Flag: {get_settings().GLOBAL_FLAG}",
    },
]


def _unescape_ldap_value(raw: str) -> str:
    """Decode RFC 4515 hex escapes (e.g. \\2a -> *) for literal matching."""
    out: List[str] = []
    i = 0
    while i < len(raw):
        if raw[i] == "\\" and i + 2 < len(raw):
            hex_part = raw[i + 1 : i + 3]
            try:
                out.append(chr(int(hex_part, 16)))
                i += 3
                continue
            except ValueError:
                pass
        out.append(raw[i])
        i += 1
    return "".join(out)


def _match_wildcard_value(record_val: str, pattern: str) -> bool:
    """Case-insensitive wildcard matching supporting escaped literals and `*`."""
    rec = record_val.lower()
    if "*" not in pattern:
        return rec == _unescape_ldap_value(pattern).lower()

    parts = [_unescape_ldap_value(p).lower() for p in pattern.split("*")]
    pos = 0
    if not pattern.startswith("*"):
        if not rec.startswith(parts[0]):
            return False
        pos = len(parts[0])
        parts = parts[1:]
    else:
        parts = parts[1:]

    end_anchored = not pattern.endswith("*")
    if end_anchored:
        last = parts.pop()
    else:
        last = None

    for part in parts:
        if not part:
            continue
        idx = rec.find(part, pos)
        if idx == -1:
            return False
        pos = idx + len(part)

    if last is not None:
        return rec[pos:].endswith(last)
    return True


def _parse_ldap_filter(expr: str, pos: int = 0) -> Tuple[Any, int]:
    """Parse a restricted LDAP filter string into an AST without eval/exec."""
    if pos >= len(expr) or expr[pos] != "(":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Malformed LDAP filter: expected '('.",
        )
    pos += 1
    if pos >= len(expr):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Malformed LDAP filter: unexpected end of filter.",
        )

    op = expr[pos]
    if op in ("&", "|"):
        pos += 1
        children = []
        while pos < len(expr) and expr[pos] == "(":
            child, pos = _parse_ldap_filter(expr, pos)
            children.append(child)
        if not children or pos >= len(expr) or expr[pos] != ")":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Malformed LDAP filter: invalid compound group.",
            )
        return (op, children), pos + 1

    if op == "!":
        pos += 1
        child, pos = _parse_ldap_filter(expr, pos)
        if pos >= len(expr) or expr[pos] != ")":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Malformed LDAP filter: expected ')' after negation.",
            )
        return ("!", child), pos + 1

    # Leaf assertion: attr=value
    close_idx = expr.find(")", pos)
    if close_idx == -1:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Malformed LDAP filter: unclosed '('.",
        )
    body = expr[pos:close_idx]
    if "(" in body:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Malformed LDAP filter: unexpected '(' inside assertion.",
        )
    if "=" not in body:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Malformed LDAP filter: missing '=' operator.",
        )
    for bad_op in (">=", "<=", "~="):
        if bad_op in body:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported LDAP operator '{bad_op}'.",
            )
    attr, val = body.split("=", 1)
    attr_clean = attr.strip().lower()
    if attr_clean not in ALLOWED_ATTRS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported LDAP attribute '{attr_clean}'. Allowed: {', '.join(sorted(ALLOWED_ATTRS))}.",
        )
    return ("=", attr_clean, val), close_idx + 1


def _eval_ldap_ast(node: Any, record: Dict[str, str]) -> bool:
    kind = node[0]
    if kind == "&":
        return all(_eval_ldap_ast(c, record) for c in node[1])
    if kind == "|":
        return any(_eval_ldap_ast(c, record) for c in node[1])
    if kind == "!":
        return not _eval_ldap_ast(node[1], record)
    if kind == "=":
        _, attr, val = node
        return _match_wildcard_value(record.get(attr, ""), val)
    return False


def _evaluate_ldap_filter(filter_str: str) -> List[EmployeeOut]:
    if len(filter_str) > MAX_FILTER_LENGTH:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"LDAP filter exceeds maximum length of {MAX_FILTER_LENGTH} characters.",
        )
    ast, end_pos = _parse_ldap_filter(filter_str, 0)
    if end_pos != len(filter_str):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Malformed LDAP filter: trailing characters after root expression.",
        )
    return [EmployeeOut(**emp) for emp in _FICTIONAL_EMPLOYEES if _eval_ldap_ast(ast, emp)]


def list_public_employees() -> List[EmployeeOut]:
    """Return only public fictional employees for normal directory listing."""
    return [
        EmployeeOut(**emp)
        for emp in _FICTIONAL_EMPLOYEES
        if emp["visibility"] == "public"
    ]


def search_directory_vulnerable(query: str) -> List[EmployeeOut]:
    """
    STAGE 5 INTENTIONALLY VULNERABLE SIMULATED LDAP DIRECTORY SEARCH.

    Vulnerability:
      Interpolates raw `query` directly into an LDAP-like filter string without
      RFC 4515 escaping, allowing injected filter clauses to bypass `(visibility=public)`.
    """
    if len(query) > MAX_QUERY_LENGTH:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Search query exceeds maximum length of {MAX_QUERY_LENGTH} characters.",
        )

    q_clean = query.strip()
    if not q_clean:
        return list_public_employees()

    # INTENTIONALLY VULNERABLE: unescaped user input inside LDAP filter
    ldap_filter = f"(|(&(visibility=public)(cn=*{q_clean}*))(&(visibility=public)(mail=*{q_clean}*)))"
    return _evaluate_ldap_filter(ldap_filter)


def escape_ldap_filter_value(value: str) -> str:
    """Escape LDAP filter special characters per RFC 4515."""
    return (
        value.replace("\\", "\\5c")
        .replace("*", "\\2a")
        .replace("(", "\\28")
        .replace(")", "\\29")
        .replace("\x00", "\\00")
    )


def search_directory_secure(query: str) -> List[EmployeeOut]:
    """
    SECURE REFERENCE IMPLEMENTATION (RFC 4515 Filter Escaping).

    Escapes all LDAP metacharacters before constructing the filter so user input
    is always treated as literal text.
    """
    if len(query) > MAX_QUERY_LENGTH:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Search query exceeds maximum length of {MAX_QUERY_LENGTH} characters.",
        )

    q_clean = query.strip()
    if not q_clean:
        return list_public_employees()

    safe_q = escape_ldap_filter_value(q_clean)
    ldap_filter = f"(|(&(visibility=public)(cn=*{safe_q}*))(&(visibility=public)(mail=*{safe_q}*)))"
    return _evaluate_ldap_filter(ldap_filter)


def _ast_has_altered_structure(ast: Any) -> bool:
    """
    Verify the parsed LDAP AST was structurally altered beyond the default
    2-branch `(|(&(visibility=public)(cn=...))(&(visibility=public)(mail=...)))` template.
    """
    if not isinstance(ast, tuple) or ast[0] != "|" or len(ast[1]) != 2:
        return True
    for child in ast[1]:
        if not isinstance(child, tuple) or child[0] != "&" or len(child[1]) != 2:
            return True
        if child[1][0] != ("=", "visibility", "public"):
            return True
    return False


def verify_stage_5_exploitation(query: str, results: List[EmployeeOut]) -> bool:
    """
    Structural + differential verification for Stage 5:
    1. Vulnerable query returned a restricted employee.
    2. Parsed LDAP AST was structurally altered from the default visibility=public tree.
    3. RFC 4515 escaped `search_directory_secure` returns 0 restricted employees.
    """
    if not any(emp.visibility == "restricted" for emp in results):
        return False
    q_clean = query.strip()
    if not q_clean:
        return False
    ldap_filter = f"(|(&(visibility=public)(cn=*{q_clean}*))(&(visibility=public)(mail=*{q_clean}*)))"
    ast, _ = _parse_ldap_filter(ldap_filter, 0)
    if not _ast_has_altered_structure(ast):
        return False
    safe_results = search_directory_secure(query)
    return not any(emp.visibility == "restricted" for emp in safe_results)
