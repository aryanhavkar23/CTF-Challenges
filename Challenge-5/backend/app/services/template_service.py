import re
from typing import Dict, List

from fastapi import HTTPException, status

STAGE_3_AUDIT_TOKEN = "AUDIT-CTX-NORTHSTAR-Q4"

MAX_SUBJECT_LENGTH = 200
MAX_BODY_LENGTH = 2000

PUBLIC_RECIPIENT_CONTEXT: Dict[str, str] = {
    "recipient_name": "Liam Thornton",
    "company": "Northstar Logistics",
    "account_tier": "Enterprise",
    "sender_name": "Jordan Hayes",
}

# Isolated Stage 3 challenge context — never returned by /presets or secure rendering
_INTERNAL_CHALLENGE_CONTEXT: Dict[str, str] = {
    "internal_audit_token": STAGE_3_AUDIT_TOKEN,
}

TEMPLATE_PRESETS: List[Dict[str, str]] = [
    {
        "id": "q4-renewal",
        "name": "Q4 Enterprise Renewal",
        "subject": "Quarterly Account Review for {{ company }}",
        "body": (
            "Hello {{ recipient_name }},\n\n"
            "Thank you for partnering with CRM under our {{ account_tier }} plan. "
            "Your dedicated account representative {{ sender_name }} would like to schedule your Q4 review.\n\n"
            "Best regards,\nCRM Account Team"
        ),
    },
    {
        "id": "onboarding-welcome",
        "name": "Onboarding Welcome",
        "subject": "Welcome to CRM, {{ recipient_name }}!",
        "body": (
            "Hi {{ recipient_name }},\n\n"
            "Your workspace for {{ company }} ({{ account_tier }}) is ready. "
            "Reach out to {{ sender_name }} anytime for onboarding assistance."
        ),
    },
]

_TAG_BLOCK_PATTERN = re.compile(r"(\{%|%\})")
_FORBIDDEN_EXPR_PATTERN = re.compile(
    r"(__|\.|\[|\]|\(|\)|\b(import|include|extends|eval|exec|open|os|sys|subprocess|globals|builtins|class|mro|subclasses|env|environ)\b)",
    re.IGNORECASE,
)
_EXPR_TOKEN_PATTERN = re.compile(r"\{\{(.*?)\}\}", re.DOTALL)


def _validate_template_syntax(template_text: str, max_len: int, field_name: str) -> None:
    """Validate template length, balanced delimiters, and strict safety boundaries."""
    if len(template_text) > max_len:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Template {field_name} exceeds maximum length of {max_len} characters.",
        )

    if _TAG_BLOCK_PATTERN.search(template_text):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Template block tags ({% ... %}), imports, and includes are prohibited.",
        )

    # Check balanced {{ and }}
    idx = 0
    while True:
        start = template_text.find("{{", idx)
        close = template_text.find("}}", idx)
        if start == -1 and close == -1:
            break
        if close != -1 and (start == -1 or close < start):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Malformed template syntax: unexpected closing '}}'.",
            )
        end = template_text.find("}}", start + 2)
        if end == -1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Malformed template syntax: unclosed '{{'.",
            )
        nested = template_text.find("{{", start + 2, end)
        if nested != -1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Malformed template syntax: nested '{{' is not allowed.",
            )
        idx = end + 2


def _evaluate_vulnerable_expression(raw_expr: str) -> str:
    """Evaluate a restricted set of harmless simulated expressions for Stage 3."""
    expr = raw_expr.strip()
    if not expr:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Empty template expression '{{ }}' is not allowed.",
        )

    if _FORBIDDEN_EXPR_PATTERN.search(expr):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Expression blocked by safety policy: attribute traversal, imports, and code execution are prohibited.",
        )

    merged_context = {**PUBLIC_RECIPIENT_CONTEXT, **_INTERNAL_CHALLENGE_CONTEXT}

    if expr in merged_context:
        return merged_context[expr]

    # Harmless simulated SSTI probe
    if expr.replace(" ", "") == "7*7":
        return "49"

    # Harmless context inspection expression revealing available template keys
    if expr == "context_keys":
        return ", ".join(merged_context.keys())

    # Harmless string transform helpers
    if expr.startswith("upper "):
        var_name = expr[6:].strip()
        if var_name in merged_context:
            return merged_context[var_name].upper()

    if expr.startswith("lower "):
        var_name = expr[6:].strip()
        if var_name in merged_context:
            return merged_context[var_name].lower()

    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail=f"Unsupported template expression: '{expr}'.",
    )


def render_template_vulnerable(subject: str, body: str) -> tuple[str, str, bool]:
    """
    STAGE 3 INTENTIONALLY VULNERABLE SIMULATED TEMPLATE RENDERER.

    - Never uses eval(), exec(), or unrestricted Jinja2.
    - Evaluates a small set of harmless expressions (`7*7`, `context_keys`, `upper`/`lower`,
      and context keys) against a merged context containing `_INTERNAL_CHALLENGE_CONTEXT`.
    """
    _validate_template_syntax(subject, MAX_SUBJECT_LENGTH, "subject")
    _validate_template_syntax(body, MAX_BODY_LENGTH, "body")

    rendered_subject = _EXPR_TOKEN_PATTERN.sub(
        lambda m: _evaluate_vulnerable_expression(m.group(1)), subject
    )
    rendered_body = _EXPR_TOKEN_PATTERN.sub(
        lambda m: _evaluate_vulnerable_expression(m.group(1)), body
    )
    hidden_exposed = STAGE_3_AUDIT_TOKEN in rendered_subject or STAGE_3_AUDIT_TOKEN in rendered_body
    return rendered_subject, rendered_body, hidden_exposed


def render_template_secure(subject: str, body: str) -> tuple[str, str]:
    """
    SECURE REFERENCE IMPLEMENTATION (Strict Public Data Substitution Only).

    - Rejects any expression that is not an exact key in `PUBLIC_RECIPIENT_CONTEXT`.
    - Never evaluates expressions (`7*7`, `context_keys`) and never exposes internal keys.
    """
    _validate_template_syntax(subject, MAX_SUBJECT_LENGTH, "subject")
    _validate_template_syntax(body, MAX_BODY_LENGTH, "body")

    def _substitute_public_only(match: re.Match[str]) -> str:
        key = match.group(1).strip()
        if key not in PUBLIC_RECIPIENT_CONTEXT:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unknown or disallowed template variable: '{key}'.",
            )
        return PUBLIC_RECIPIENT_CONTEXT[key]

    return (
        _EXPR_TOKEN_PATTERN.sub(_substitute_public_only, subject),
        _EXPR_TOKEN_PATTERN.sub(_substitute_public_only, body),
    )
