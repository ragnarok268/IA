"""Grounded hypothesis generation for Canary."""

from __future__ import annotations

from .models import DiagnosticHypothesis, EvidenceItem, FailureClassification


SUMMARY_BY_SOURCE = {
    "constraint:no_telemetry": "A telemetry or tracking integration may have been added or retained in the inspected implementation.",
    "constraint:local_first": "The implementation may now depend on an external network client or remote service path.",
    "constraint:read_only": "A destructive filesystem operation may have been introduced into code covered by the read-only constraint.",
    "constraint:no_shell_execution": "A shell execution path may have been introduced into the inspected implementation.",
}


def generate_hypotheses(
    classification: FailureClassification,
    evidence: list[EvidenceItem],
) -> list[DiagnosticHypothesis]:
    grouped: dict[str, list[EvidenceItem]] = {}
    for item in evidence:
        grouped.setdefault(item.source, []).append(item)

    hypotheses: list[DiagnosticHypothesis] = []
    for index, source in enumerate(sorted(grouped), start=1):
        if len(hypotheses) >= 3:
            break
        supporting = grouped[source]
        summary = SUMMARY_BY_SOURCE.get(source)
        if summary is None:
            continue
        hypotheses.append(
            DiagnosticHypothesis(
                id=f"hypothesis-{index:03d}",
                summary=summary,
                confidence=max(min(classification.confidence - 0.08, 0.99), 0.4),
                supporting_evidence_ids=[item.id for item in supporting],
                assumptions=[],
            )
        )
    return hypotheses
