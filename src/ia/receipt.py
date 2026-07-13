"""Receipt generation helpers."""

from __future__ import annotations

import json
from pathlib import Path

from .canary.models import CanaryReport
from .scanner import AuditResult, ConstraintResult


def build_markdown_receipt(
    result: AuditResult,
    canary_report: CanaryReport | None = None,
    canary_error: str | None = None,
) -> str:
    lines = [
        "# Audit Receipt",
        "",
        f"Repository: `{result.repo_path}`",
        "",
    ]
    for constraint in result.constraints:
        lines.extend(render_constraint(constraint))
    lines.extend(
        [
            "## Final decision",
            "",
            result.final_decision.value,
            "",
        ]
    )
    if canary_report is not None or canary_error is not None:
        lines.extend(render_canary_section(canary_report, canary_error))
    return "\n".join(lines)


def render_constraint(constraint: ConstraintResult) -> list[str]:
    lines = [
        f"## {constraint.constraint}",
        "",
        f"- Requested vs Observed: `{constraint.requested}` vs {constraint.observed}",
        f"- Constraint: `{constraint.constraint}`",
        f"- Status: `{constraint.status.value}`",
        "- Evidence:",
    ]
    if constraint.evidence:
        for evidence in constraint.evidence:
            lines.append(
                "  - "
                f"file `{evidence.path}`, "
                f"line `{evidence.line_number}`, "
                f"rule `{evidence.pattern}`, "
                f"evidence `{evidence.line}`"
            )
    else:
        lines.append("  - None")
    lines.append("")
    return lines


def render_canary_section(canary_report: CanaryReport | None, canary_error: str | None) -> list[str]:
    lines = [
        "## Canary",
        "",
    ]
    if canary_error is not None:
        lines.extend(
            [
                "- Status: `unavailable`",
                f"- Reason: {canary_error}",
                "",
            ]
        )
        return lines
    if canary_report is None:
        lines.extend(["- Status: `unavailable`", "- Reason: Canary report was not generated", ""])
        return lines

    lines.append(f"- Schema version: `{canary_report.schema_version}`")
    lines.append(f"- Status: `{canary_report.status}`")
    if canary_report.classification is not None:
        lines.append(
            "- Classification: "
            f"`{canary_report.classification.category.value}` "
            f"(confidence `{canary_report.classification.confidence:.2f}`)"
        )
        lines.append("- Reasons:")
        for reason in canary_report.classification.reasons:
            lines.append(f"  - {reason}")
    lines.append("")

    lines.append("### Evidence")
    lines.append("")
    if canary_report.evidence:
        for item in canary_report.evidence:
            lines.append(f"- `{item.id}` `{item.code}`: {item.summary}")
            if item.location is not None:
                lines.append(f"  - Location: `{item.location}`")
            if item.expected is not None:
                lines.append(f"  - Expected: {item.expected}")
            if item.observed is not None:
                lines.append(f"  - Observed: {item.observed}")
            lines.append(f"  - Severity: `{item.severity}`")
    else:
        lines.append("- None")
    lines.append("")

    lines.append("### Hypotheses")
    lines.append("")
    if canary_report.hypotheses:
        for hypothesis in canary_report.hypotheses:
            lines.append(f"- `{hypothesis.id}`: {hypothesis.summary}")
            lines.append(f"  - Confidence: `{hypothesis.confidence:.2f}`")
            lines.append(f"  - Supporting evidence: {', '.join(hypothesis.supporting_evidence_ids) or 'None'}")
            lines.append(f"  - Assumptions: {', '.join(hypothesis.assumptions) or 'None'}")
    else:
        lines.append("- None")
    lines.append("")

    lines.append("### Repair candidates")
    lines.append("")
    if canary_report.repair_candidates:
        for repair in canary_report.repair_candidates:
            lines.append(f"- `{repair.id}`: {repair.summary}")
            lines.append(f"  - Scope: {repair.scope}")
            lines.append(f"  - Risk: `{repair.risk}`")
            lines.append(f"  - Confidence: `{repair.confidence:.2f}`")
            lines.append(f"  - Affected locations: {', '.join(repair.affected_locations) or 'None'}")
            lines.append(f"  - Prerequisites: {', '.join(repair.prerequisites) or 'None'}")
            lines.append(f"  - Verification action: {repair.verification_action}")
    else:
        lines.append("- None")
    lines.append("")

    lines.append("### Regression recommendations")
    lines.append("")
    if canary_report.regression_recommendations:
        for recommendation in canary_report.regression_recommendations:
            lines.append(f"- `{recommendation.id}`: {recommendation.description}")
            lines.append(f"  - Source failure: `{recommendation.source_failure}`")
            lines.append(f"  - Suggested assertion: {recommendation.suggested_assertion}")
            lines.append(f"  - Scope: {recommendation.scope}")
    else:
        lines.append("- None")
    lines.append("")
    return lines


def build_json_receipt(
    result: AuditResult,
    canary_report: CanaryReport | None = None,
    canary_error: str | None = None,
) -> dict[str, object]:
    payload = result.to_dict()
    payload["verification"] = {"satisfied": result.final_decision.value == "PASS"}
    if canary_report is not None:
        payload["canary"] = canary_report.to_dict()
    elif canary_error is not None:
        payload["canary"] = {
            "schema_version": "1",
            "status": "unavailable",
            "reason": canary_error,
        }
    return payload


def write_receipts(
    root: Path,
    result: AuditResult,
    canary_report: CanaryReport | None = None,
    canary_error: str | None = None,
) -> tuple[Path, Path]:
    markdown_path = root / "audit_receipt.md"
    json_path = root / "audit_receipt.json"

    markdown_path.write_text(
        build_markdown_receipt(result, canary_report=canary_report, canary_error=canary_error),
        encoding="utf-8",
    )
    json_path.write_text(
        json.dumps(
            build_json_receipt(result, canary_report=canary_report, canary_error=canary_error),
            indent=2,
            sort_keys=True,
        ),
        encoding="utf-8",
    )
    return markdown_path, json_path
