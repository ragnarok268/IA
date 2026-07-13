"""Evidence extraction for Canary."""

from __future__ import annotations

from typing import Iterable

from ..scanner import AuditResult, ConstraintResult, Evidence
from .models import EvidenceItem

EXPECTED_BY_CONSTRAINT = {
    "no_telemetry": "No telemetry or tracking SDK usage",
    "local_first": "Local-first implementation without intentional external network usage",
    "read_only": "No destructive filesystem operations when read_only is enabled",
    "no_shell_execution": "No shell execution pathways",
}

CODE_BY_CONSTRAINT = {
    "no_telemetry": "telemetry_detected",
    "local_first": "external_network_usage",
    "read_only": "destructive_operation_detected",
    "no_shell_execution": "shell_execution_detected",
}

SEVERITY_BY_CONSTRAINT = {
    "no_telemetry": "high",
    "local_first": "medium",
    "read_only": "high",
    "no_shell_execution": "high",
}


def collect_evidence(verification_result: AuditResult) -> list[EvidenceItem]:
    failed_constraints = [item for item in verification_result.constraints if item.status.value == "FAIL"]
    raw_items: list[tuple[str, str, str | None, str | None, str | None, str, tuple[int, str, int, str, str]]] = []

    for constraint in failed_constraints:
        if constraint.evidence:
            for evidence in sorted(constraint.evidence, key=_sort_evidence_key):
                raw_items.append(_from_scanner_evidence(constraint, evidence))
        else:
            raw_items.append(_from_constraint_only(constraint))

    evidence_items: list[EvidenceItem] = []
    for index, item in enumerate(raw_items, start=1):
        code, summary, location, expected, observed, severity, _ = item
        source = item_source(code)
        evidence_items.append(
            EvidenceItem(
                id=f"evidence-{index:03d}",
                code=code,
                summary=summary,
                source=source,
                location=location,
                expected=expected,
                observed=observed,
                severity=severity,
            )
        )
    return evidence_items


def item_source(code: str) -> str:
    if code.startswith("telemetry_"):
        return "constraint:no_telemetry"
    if code.startswith("network_") or code == "external_network_usage":
        return "constraint:local_first"
    if code.startswith("destructive_"):
        return "constraint:read_only"
    if code.startswith("shell_"):
        return "constraint:no_shell_execution"
    return "constraint:verification"


def evidence_for_constraint(evidence_items: Iterable[EvidenceItem], constraint: str) -> list[EvidenceItem]:
    prefix = f"constraint:{constraint}"
    return [item for item in evidence_items if item.source == prefix]


def _from_scanner_evidence(
    constraint: ConstraintResult,
    evidence: Evidence,
) -> tuple[str, str, str | None, str | None, str | None, str, tuple[int, str, int, str, str]]:
    code = _code_for_constraint(constraint.constraint)
    summary = _summary_for_constraint(constraint.constraint, evidence.pattern)
    location = normalize_location(evidence.path, evidence.line_number)
    expected = EXPECTED_BY_CONSTRAINT.get(constraint.constraint)
    observed = evidence.line or constraint.observed
    severity = SEVERITY_BY_CONSTRAINT.get(constraint.constraint, "unknown")
    key = _sort_evidence_key(evidence)
    return code, summary, location, expected, observed, severity, key


def _from_constraint_only(
    constraint: ConstraintResult,
) -> tuple[str, str, str | None, str | None, str | None, str, tuple[int, str, int, str, str]]:
    code = _code_for_constraint(constraint.constraint)
    summary = f"{constraint.constraint} failed during IA verification"
    expected = EXPECTED_BY_CONSTRAINT.get(constraint.constraint)
    observed = constraint.observed
    severity = SEVERITY_BY_CONSTRAINT.get(constraint.constraint, "unknown")
    return code, summary, None, expected, observed, severity, (0, constraint.constraint, 0, "", "")


def _code_for_constraint(constraint: str) -> str:
    return CODE_BY_CONSTRAINT.get(constraint, "verification_failure")


def _summary_for_constraint(constraint: str, pattern: str) -> str:
    if constraint == "no_telemetry":
        return f"Telemetry indicator `{pattern}` was detected"
    if constraint == "local_first":
        return f"External network indicator `{pattern}` was detected"
    if constraint == "read_only":
        return f"Destructive filesystem indicator `{pattern}` was detected"
    if constraint == "no_shell_execution":
        return f"Shell execution indicator `{pattern}` was detected"
    return f"Verification finding `{pattern}` was detected"


def normalize_location(path: str | None, line_number: int | None = None) -> str | None:
    if not path:
        return None
    normalized = path.replace("\\", "/")
    if line_number and line_number > 0:
        return f"{normalized}:{line_number}"
    return normalized


def _sort_evidence_key(evidence: Evidence) -> tuple[int, str, int, str, str]:
    return (_pattern_priority(evidence.pattern), evidence.path, evidence.line_number, evidence.pattern, evidence.line)


def _pattern_priority(pattern: str) -> int:
    if pattern == "intentional external service usage":
        return 1
    return 0
