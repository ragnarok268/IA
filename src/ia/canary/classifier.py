"""Deterministic failure classification for Canary."""

from __future__ import annotations

from ..scanner import AuditResult
from .models import EvidenceItem, FailureCategory, FailureClassification


def classify_failure(verification_result: AuditResult, evidence: list[EvidenceItem]) -> FailureClassification:
    failed_constraints = [item.constraint for item in verification_result.constraints if item.status.value == "FAIL"]
    reasons = build_reasons(failed_constraints, evidence)

    if not failed_constraints:
        return FailureClassification(FailureCategory.UNCLASSIFIED, 0.0, ["No failed IA constraints were provided"])

    failed_set = set(failed_constraints)
    if "no_shell_execution" in failed_set or "no_telemetry" in failed_set:
        return FailureClassification(FailureCategory.SECURITY_ISSUE, 0.94, reasons)
    if "local_first" in failed_set and len(failed_set) == 1:
        return FailureClassification(FailureCategory.UNEXPECTED_BEHAVIOR, 0.9, reasons)
    if "read_only" in failed_set and len(failed_set) == 1:
        return FailureClassification(FailureCategory.UNEXPECTED_BEHAVIOR, 0.88, reasons)
    if len(failed_set) > 1:
        return FailureClassification(FailureCategory.REGRESSION, 0.86, reasons)
    return FailureClassification(FailureCategory.UNCLASSIFIED, 0.5, reasons)


def build_reasons(failed_constraints: list[str], evidence: list[EvidenceItem]) -> list[str]:
    reasons: list[str] = []
    if "no_telemetry" in failed_constraints:
        reasons.extend(_reasons_for_source(evidence, "constraint:no_telemetry", "Telemetry indicators were detected"))
    if "local_first" in failed_constraints:
        reasons.extend(
            _reasons_for_source(evidence, "constraint:local_first", "Intentional external network usage was detected")
        )
    if "read_only" in failed_constraints:
        reasons.extend(
            _reasons_for_source(
                evidence,
                "constraint:read_only",
                "Destructive filesystem operations were detected while read_only was enabled",
            )
        )
    if "no_shell_execution" in failed_constraints:
        reasons.extend(
            _reasons_for_source(
                evidence,
                "constraint:no_shell_execution",
                "Shell execution indicators were detected in the inspected implementation",
            )
        )
    return reasons or ["IA reported a failed verification result without enough detail to classify it confidently"]


def _reasons_for_source(evidence: list[EvidenceItem], source: str, fallback: str) -> list[str]:
    matches = [item for item in evidence if item.source == source][:2]
    if not matches:
        return [fallback]
    reasons: list[str] = []
    for item in matches:
        if item.location is not None:
            reasons.append(f"{fallback}: {item.summary} at {item.location}")
        else:
            reasons.append(f"{fallback}: {item.summary}")
    return reasons
