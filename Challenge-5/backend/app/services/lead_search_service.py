from typing import Any, Dict, List

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.customer import Lead
from app.schemas.lead import LeadOut

ALLOWED_FIELDS = {"full_name", "email", "company", "source", "stage"}
ALLOWED_OPERATORS = {"$eq", "$ne", "$contains", "$in"}


def _validate_filter_dict(filters: Dict[str, Any]) -> None:
    """Validate that only whitelisted fields and operators are used."""
    if not isinstance(filters, dict):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Filters must be a JSON object.",
        )

    for field, condition in filters.items():
        if field not in ALLOWED_FIELDS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported filter field: '{field}'. Allowed: {', '.join(sorted(ALLOWED_FIELDS))}.",
            )

        if isinstance(condition, dict):
            if not condition:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Empty operator object for field '{field}'.",
                )
            for op, val in condition.items():
                if op not in ALLOWED_OPERATORS:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Unsupported operator: '{op}'. Allowed: {', '.join(sorted(ALLOWED_OPERATORS))}.",
                    )
                if op == "$in":
                    if not isinstance(val, list) or not all(isinstance(x, str) for x in val):
                        raise HTTPException(
                            status_code=status.HTTP_400_BAD_REQUEST,
                            detail="Operator '$in' requires a list of strings.",
                        )
                elif not isinstance(val, (str, int, float, bool)):
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Operator '{op}' requires a scalar value.",
                    )
        elif not isinstance(condition, str):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid filter value for '{field}'.",
            )


def _matches_condition(record_value: Any, condition: Any) -> bool:
    """Evaluate a single validated NoSQL-like condition against a lead attribute."""
    text_val = "" if record_value is None else str(record_value)

    if isinstance(condition, str):
        if condition == "":
            return True
        return condition.lower() in text_val.lower()

    if isinstance(condition, dict):
        for op, target in condition.items():
            target_str = str(target)
            if op == "$eq" and text_val.lower() != target_str.lower():
                return False
            if op == "$ne" and text_val.lower() == target_str.lower():
                return False
            if op == "$contains" and target_str.lower() not in text_val.lower():
                return False
            if op == "$in" and text_val.lower() not in [x.lower() for x in target]:
                return False
        return True

    return False


def search_leads_vulnerable(db: Session, filters: Dict[str, Any]) -> List[LeadOut]:
    """
    STAGE 2 INTENTIONALLY VULNERABLE SIMULATED NOSQL LEAD SEARCH.

    Vulnerability:
      The engine initializes a default visibility exclusion (`stage != 'Closed-Restricted'`)
      and merges user-supplied filter objects directly into the query dictionary.
      Passing an operator object on `stage` (e.g., `{"stage": {"$ne": "none"}}` or
      `{"stage": {"$eq": "Closed-Restricted"}}`) overwrites the default exclusion filter.
    """
    _validate_filter_dict(filters)

    # Default visibility filter intended to exclude confidential leads
    query_filter: Dict[str, Any] = {"stage": {"$ne": "Closed-Restricted"}}

    # INTENTIONALLY VULNERABLE: user-supplied filter keys/operators overwrite base constraints
    for field, condition in filters.items():
        if condition == "":
            continue
        query_filter[field] = condition

    all_leads = db.query(Lead).order_by(Lead.id.asc()).all()
    matched = []
    for lead in all_leads:
        if all(_matches_condition(getattr(lead, f), cond) for f, cond in query_filter.items()):
            matched.append(LeadOut.model_validate(lead))
    return matched


def search_leads_secure(db: Session, filters: Dict[str, Any]) -> List[LeadOut]:
    """
    SECURE REFERENCE IMPLEMENTATION (Strict Scalar Validation + Immutable Visibility Filter).

    - Rejects any dict/operator object in user-supplied filters.
    - Enforces `is_hidden == False` independently of user filters.
    """
    _validate_filter_dict(filters)

    for field, condition in filters.items():
        if not isinstance(condition, str):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid filter for '{field}': only plain text values are permitted.",
            )

    visible_leads = (
        db.query(Lead)
        .filter(Lead.is_hidden.is_(False))
        .order_by(Lead.id.asc())
        .all()
    )
    matched = []
    for lead in visible_leads:
        if all(
            _matches_condition(getattr(lead, f), cond)
            for f, cond in filters.items()
            if cond != ""
        ):
            matched.append(LeadOut.model_validate(lead))
    return matched
