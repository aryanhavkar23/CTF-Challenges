import re
from typing import Dict, List

from fastapi import HTTPException, status

STAGE_4_AUDIT_TOKEN = "AUDIT-INTEGRITY-Q4-REVENUE-EXPANSION"

ALLOWED_REPORT_TYPES = {"revenue", "pipeline", "activity"}
ALLOWED_QUARTERS = {"Q1", "Q2", "Q3", "Q4"}

REPORT_OPTIONS: List[Dict[str, str]] = [
    {
        "id": "revenue",
        "name": "Quarterly Revenue Summary",
        "description": "Closed-won enterprise revenue breakdown by quarter.",
    },
    {
        "id": "pipeline",
        "name": "Sales Pipeline Forecast",
        "description": "Open deal volume across Discovery, Qualified, Proposal, and Negotiation.",
    },
    {
        "id": "activity",
        "name": "Account Activity & SLA",
        "description": "Active customer engagement and SLA compliance metrics.",
    },
]

_FICTIONAL_REPORTS: Dict[str, Dict[str, str]] = {
    "revenue": {
        "Q1": "Q1 Revenue Summary: $145,000 across 2 enterprise deals (Northstar Logistics, BluePeak Manufacturing).",
        "Q2": "Q2 Revenue Summary: $198,000 across 3 enterprise deals (Harborline Medical, Suncrest Energy, MetroGrid Transit).",
        "Q3": "Q3 Revenue Summary: $242,000 across 3 enterprise deals (Ironclad Security, ClearWave Telecom, Oakwood Financial).",
        "Q4": "Q4 Revenue Summary: $311,000 across 4 enterprise deals (Northstar Logistics, BluePeak Manufacturing, Suncrest Energy, Ironclad Security).",
    },
    "pipeline": {
        "Q1": "Q1 Pipeline Forecast: $180,000 open across 4 deals.",
        "Q2": "Q2 Pipeline Forecast: $225,000 open across 5 deals.",
        "Q3": "Q3 Pipeline Forecast: $265,000 open across 4 deals.",
        "Q4": "Q4 Pipeline Forecast: $311,000 open (Discovery $42,000 | Qualified $64,000 | Proposal $85,000 | Negotiation $120,000).",
    },
    "activity": {
        "Q1": "Q1 Account Activity: 10 active accounts, 97.9% SLA compliance.",
        "Q2": "Q2 Account Activity: 11 active accounts, 98.1% SLA compliance.",
        "Q3": "Q3 Account Activity: 12 active accounts, 98.3% SLA compliance.",
        "Q4": "Q4 Account Activity: 12 active customer accounts, 98.4% SLA compliance.",
    },
}

_CHAIN_SPLIT_PATTERN = re.compile(r"\s*(?:;|&&)\s*")


def _run_simulated_command(segment: str) -> tuple[str, str]:
    """
    Execute a single whitelisted simulated report command in-memory.
    Never invokes OS shells, subprocesses, or filesystem/network operations.
    """
    tokens = segment.strip().split()
    if not tokens:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Empty simulated command segment.",
        )

    cmd = tokens[0].lower()

    if cmd == "gen-report":
        if len(tokens) < 2:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="gen-report requires a report type.",
            )
        rtype = tokens[1].lower()
        quarter = tokens[2].upper() if len(tokens) >= 3 else "Q4"
        if rtype not in ALLOWED_REPORT_TYPES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unknown report type '{rtype}'.",
            )
        if quarter not in ALLOWED_QUARTERS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid quarter '{quarter}'. Expected Q1, Q2, Q3, or Q4.",
            )
        return "gen-report", _FICTIONAL_REPORTS[rtype][quarter]

    if cmd == "list-reports":
        return "list-reports", "Available simulated operations: gen-report <type> <quarter>, list-reports, read-audit"

    if cmd == "read-audit":
        return "read-audit", f"[RESTRICTED AUDIT LOG] Executive report integrity token: {STAGE_4_AUDIT_TOKEN}"

    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail=f"Unsupported simulated command '{cmd}'. Allowed commands: gen-report, list-reports, read-audit.",
    )


def generate_report_vulnerable(report_type: str, quarter: str) -> tuple[List[str], str, bool]:
    """
    STAGE 4 INTENTIONALLY VULNERABLE SIMULATED COMMAND INTERPRETER.

    Vulnerability:
      Concatenates `report_type` and `quarter` into a simulated command string
      `gen-report {report_type} {quarter}` and splits on `;` or `&&` to dispatch
      multiple simulated commands.
    """
    rtype = report_type.strip().lower()
    if rtype not in ALLOWED_REPORT_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported report type '{report_type}'.",
        )

    q_clean = quarter.strip()
    if not q_clean or len(q_clean) > 80:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Quarter parameter must be between 1 and 80 characters.",
        )

    # INTENTIONALLY VULNERABLE: unsafe command string construction
    command_line = f"gen-report {rtype} {q_clean}"
    segments = [seg for seg in _CHAIN_SPLIT_PATTERN.split(command_line) if seg.strip()]

    if len(segments) > 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Too many chained simulated commands (maximum 2).",
        )

    executed_ops: List[str] = []
    outputs: List[str] = []
    for seg in segments:
        op_name, out = _run_simulated_command(seg)
        executed_ops.append(op_name)
        outputs.append(out)

    combined_output = "\n".join(outputs)
    audit_exposed = STAGE_4_AUDIT_TOKEN in combined_output
    return executed_ops, combined_output, audit_exposed


def generate_report_secure(report_type: str, quarter: str) -> tuple[List[str], str]:
    """
    SECURE REFERENCE IMPLEMENTATION (Structured Arguments + Strict Allowlist).

    Never constructs or parses a command string; validates `report_type` and `quarter`
    against strict enums and looks up the report directly.
    """
    rtype = report_type.strip().lower()
    q_upper = quarter.strip().upper()
    if rtype not in ALLOWED_REPORT_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported report type '{report_type}'.",
        )
    if q_upper not in ALLOWED_QUARTERS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid quarter '{quarter}'. Must be one of Q1, Q2, Q3, Q4.",
        )
    return ["gen-report"], _FICTIONAL_REPORTS[rtype][q_upper]


def verify_stage_4_exploitation(
    report_type: str,
    quarter: str,
    executed_ops: List[str],
    audit_exposed: bool,
) -> bool:
    """
    Differential + structural verification for Stage 4:
    1. `read-audit` must have been executed from an injected chained segment (index >= 1).
    2. `generate_report_secure` must reject the injected `quarter` parameter.
    """
    if not audit_exposed:
        return False
    chained_audit = any(idx >= 1 and op == "read-audit" for idx, op in enumerate(executed_ops))
    if not chained_audit:
        return False
    try:
        generate_report_secure(report_type, quarter)
        return False
    except HTTPException:
        return True
