"""Regression recommendation generation for Canary."""

from __future__ import annotations

from .models import EvidenceItem, RegressionRecommendation


def generate_regression_recommendations(evidence: list[EvidenceItem]) -> list[RegressionRecommendation]:
    recommendations: list[RegressionRecommendation] = []
    for index, item in enumerate(evidence[:3], start=1):
        recommendations.append(
            RegressionRecommendation(
                id=f"regression-{index:03d}",
                description=_description_for_evidence(item),
                source_failure=item.id,
                suggested_assertion=_assertion_for_evidence(item),
                scope=_scope_for_evidence(item),
            )
        )
    return recommendations


def _description_for_evidence(item: EvidenceItem) -> str:
    if item.source == "constraint:no_telemetry":
        return "Verify the affected surface no longer imports or initializes telemetry or tracking SDKs."
    if item.source == "constraint:local_first":
        return "Verify the affected surface no longer depends on intentional external network calls."
    if item.source == "constraint:read_only":
        return "Verify the affected surface does not execute destructive filesystem operations under the declared read-only constraint."
    if item.source == "constraint:no_shell_execution":
        return "Verify the affected surface no longer exposes shell execution pathways."
    return "Verify the original IA failure condition is no longer present."


def _assertion_for_evidence(item: EvidenceItem) -> str:
    if item.source == "constraint:no_telemetry":
        return "No telemetry or tracking indicators are detected in the affected locations."
    if item.source == "constraint:local_first":
        return "No intentional external network usage remains in the affected locations."
    if item.source == "constraint:read_only":
        return "No destructive filesystem operations remain in the affected locations while read_only is enabled."
    if item.source == "constraint:no_shell_execution":
        return "No shell execution indicators remain in the affected locations."
    return "The original IA failure no longer reproduces."


def _scope_for_evidence(item: EvidenceItem) -> str:
    if item.location is None:
        return "repository verification scope"
    return item.location.split(":", 1)[0]
