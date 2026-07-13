"""Canary orchestration."""

from __future__ import annotations

from ..rules import Status
from ..scanner import AuditResult
from .classifier import classify_failure
from .evidence import collect_evidence
from .hypotheses import generate_hypotheses
from .models import CanaryReport
from .regression import generate_regression_recommendations
from .repair import generate_repair_candidates


def analyze_failure(
    intent: dict[str, bool],
    verification_result: AuditResult,
    context: dict[str, object] | None = None,
) -> CanaryReport | None:
    del intent
    del context
    if verification_result.final_decision is not Status.FAIL:
        return None

    evidence = collect_evidence(verification_result)
    classification = classify_failure(verification_result, evidence)
    hypotheses = generate_hypotheses(classification, evidence)
    evidence_groups = group_locations_by_source(evidence)
    repair_candidates = generate_repair_candidates(classification, evidence_groups)
    regression_recommendations = generate_regression_recommendations(evidence)
    return CanaryReport(
        classification=classification,
        evidence=evidence,
        hypotheses=hypotheses,
        repair_candidates=repair_candidates,
        regression_recommendations=regression_recommendations,
    )


def group_locations_by_source(evidence: list) -> dict[str, list[str]]:
    grouped: dict[str, list[str]] = {}
    for item in evidence:
        locations = grouped.setdefault(item.source, [])
        if item.location is None:
            continue
        normalized = item.location.split(":", 1)[0]
        if normalized not in locations:
            locations.append(normalized)
    for key in grouped:
        grouped[key] = sorted(grouped[key])
    return grouped
