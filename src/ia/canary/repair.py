"""Bounded repair recommendation generation for Canary."""

from __future__ import annotations

from .models import FailureClassification, RepairCandidate


REPAIR_TEMPLATES = {
    "constraint:no_telemetry": (
        "Remove the detected telemetry or tracking integration from the affected code path.",
        "targeted source change",
        "medium",
    ),
    "constraint:local_first": (
        "Remove the external network dependency or replace it with a local-only implementation that satisfies the declared local_first constraint.",
        "targeted source change",
        "medium",
    ),
    "constraint:read_only": (
        "Remove or refactor the destructive filesystem operation so the implementation remains read-only under the declared constraint.",
        "targeted source change",
        "medium",
    ),
    "constraint:no_shell_execution": (
        "Remove the shell execution path or replace it with a non-shell implementation that satisfies the declared constraint.",
        "targeted source change",
        "high",
    ),
}


def generate_repair_candidates(classification: FailureClassification, evidence_groups: dict[str, list[str]]) -> list[RepairCandidate]:
    candidates: list[RepairCandidate] = []
    for index, source in enumerate(sorted(evidence_groups), start=1):
        summary, scope, risk = REPAIR_TEMPLATES.get(
            source,
            (
                "Clarify the declared requirement and apply the smallest change that resolves the reported IA failure.",
                "verification boundary",
                "unknown",
            ),
        )
        candidates.append(
            RepairCandidate(
                id=f"repair-{index:03d}",
                summary=summary,
                scope=scope,
                risk=risk,
                confidence=max(min(classification.confidence - 0.12, 0.95), 0.35),
                affected_locations=sorted(evidence_groups[source]),
                prerequisites=[],
                verification_action="Re-run the original IA verification",
            )
        )
    if classification.category.value == "intent_ambiguity":
        candidates.append(
            RepairCandidate(
                id=f"repair-{len(candidates) + 1:03d}",
                summary="Clarify the intended repository constraint in intent.yaml before attempting a code repair.",
                scope="declared requirements",
                risk="low",
                confidence=0.7,
                affected_locations=[],
                prerequisites=[],
                verification_action="Update the declared requirement, then re-run the original IA verification",
            )
        )
    return candidates
