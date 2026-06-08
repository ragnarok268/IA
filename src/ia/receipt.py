"""Receipt generation helpers."""

from __future__ import annotations

import json
from pathlib import Path

from .scanner import AuditResult, ConstraintResult


def build_markdown_receipt(result: AuditResult) -> str:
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


def write_receipts(root: Path, result: AuditResult) -> tuple[Path, Path]:
    markdown_path = root / "audit_receipt.md"
    json_path = root / "audit_receipt.json"

    markdown_path.write_text(build_markdown_receipt(result), encoding="utf-8")
    json_path.write_text(json.dumps(result.to_dict(), indent=2, sort_keys=True), encoding="utf-8")
    return markdown_path, json_path
