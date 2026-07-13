"""CLI entry points for internal-audit."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .canary import analyze_failure
from .receipt import write_receipts
from .scanner import verify_repository

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_INTENT = {
    "no_telemetry": True,
    "local_first": True,
    "read_only": False,
    "no_shell_execution": True,
}


class IntentParseError(ValueError):
    """Raised when intent.yaml contains unsupported syntax."""


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "init":
        return run_init(Path.cwd())
    if args.command == "verify":
        return run_verify(Path.cwd())
    if args.command == "scaffold":
        return run_scaffold(Path.cwd())
    if args.command == "check":
        return run_check(Path.cwd())
    if args.command == "demo":
        return run_demo()
    parser.print_help()
    return 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="ia", description="Verify a repository against an intent contract.")
    subparsers = parser.add_subparsers(dest="command")
    subparsers.add_parser("init", help="Create a default intent.yaml if it is missing.")
    subparsers.add_parser("verify", help="Verify the current repository and write audit receipts.")
    subparsers.add_parser("scaffold", help="Create a Codex-ready IA scaffold in the current repository.")
    subparsers.add_parser("check", help="Agent-friendly alias for verify.")
    subparsers.add_parser("demo", help="Run the built-in drift demo and report the results.")
    return parser


def run_init(root: Path) -> int:
    intent_path = root / "intent.yaml"
    if intent_path.exists():
        print(f"intent.yaml already exists at {intent_path}")
        return 0
    intent_path.write_text(default_intent_text(), encoding="utf-8")
    print(f"Created {intent_path.name}")
    return 0


def run_verify(root: Path) -> int:
    intent_path = root / "intent.yaml"
    if not intent_path.exists():
        print("intent.yaml not found. Run `ia init` first.", file=sys.stderr)
        return 2

    intent = load_intent(intent_path)
    if intent is None:
        return 2

    result = verify_repository(root, intent)
    canary_report = None
    canary_error = None
    if result.final_decision.value == "FAIL":
        try:
            canary_report = analyze_failure(intent, result)
        except Exception as exc:  # pragma: no cover - defensive fail-open path
            canary_error = normalize_canary_error(exc)
    markdown_path, json_path = write_receipts(root, result, canary_report=canary_report, canary_error=canary_error)
    print(f"Wrote {markdown_path.name}")
    print(f"Wrote {json_path.name}")
    print(f"Final decision: {result.final_decision.value}")
    if result.final_decision.value == "FAIL":
        if canary_report is not None and canary_report.classification is not None:
            print(
                "Canary classification: "
                f"{canary_report.classification.category.value} "
                f"({canary_report.classification.confidence:.2f})"
            )
            top_evidence = canary_report.evidence[0] if canary_report.evidence else None
            if top_evidence is not None:
                top_location = top_evidence.location or "unknown location"
                print(f"Top evidence: {top_evidence.summary} at {top_location}")
            top_repair = canary_report.repair_candidates[0] if canary_report.repair_candidates else None
            if top_repair is not None:
                print(f"Top repair recommendation: {top_repair.summary}")
            print(f"Canary receipt: {markdown_path.name}")
        elif canary_error is not None:
            print("Canary status: unavailable")
            print(f"reason: {canary_error}")
    return 0 if result.final_decision.value == "PASS" else 1


def run_check(root: Path) -> int:
    return run_verify(root)


def run_scaffold(root: Path) -> int:
    intent_path = root / "intent.yaml"
    if not intent_path.exists():
        intent_path.write_text(default_intent_text(), encoding="utf-8")
        print(f"Created {intent_path.name}")
    else:
        print(f"{intent_path.name} already exists at {intent_path}")

    ia_dir = root / ".ia"
    ia_dir.mkdir(parents=True, exist_ok=True)
    instructions_path = ia_dir / "IA_INSTRUCTIONS.md"
    ps1_path = ia_dir / "codex_check.ps1"
    sh_path = ia_dir / "codex_check.sh"

    instructions_path.write_text(scaffold_instructions_text(), encoding="utf-8")
    ps1_path.write_text(scaffold_powershell_text(), encoding="utf-8")
    sh_path.write_text(scaffold_shell_text(), encoding="utf-8")

    print(f"Created {instructions_path.relative_to(root).as_posix()}")
    print(f"Created {ps1_path.relative_to(root).as_posix()}")
    print(f"Created {sh_path.relative_to(root).as_posix()}")
    return 0


def run_demo() -> int:
    drifted_root = PROJECT_ROOT / "demo" / "requested_local_notes_app"
    fixed_root = PROJECT_ROOT / "demo" / "requested_local_notes_app_fixed"

    drifted_decision = run_demo_check(drifted_root)
    fixed_decision = run_demo_check(fixed_root)

    print(f"drifted app: {drifted_decision}")
    print(f"fixed app: {fixed_decision}")
    print(f"demo result: {'PASS' if drifted_decision == 'FAIL' and fixed_decision == 'PASS' else 'FAIL'}")
    return 0 if drifted_decision == "FAIL" and fixed_decision == "PASS" else 1


def run_demo_check(root: Path) -> str:
    intent = load_intent(root / "intent.yaml")
    if intent is None:
        raise SystemExit(2)
    result = verify_repository(root, intent)
    canary_report = None
    canary_error = None
    if result.final_decision.value == "FAIL":
        try:
            canary_report = analyze_failure(intent, result)
        except Exception as exc:  # pragma: no cover - defensive fail-open path
            canary_error = normalize_canary_error(exc)
    write_receipts(root, result, canary_report=canary_report, canary_error=canary_error)
    return result.final_decision.value


def load_intent(intent_path: Path) -> dict[str, bool] | None:
    try:
        loaded = parse_intent_text(intent_path.read_text(encoding="utf-8"))
    except IntentParseError as exc:
        print(f"Invalid intent.yaml: {exc}", file=sys.stderr)
        return None
    return {key: bool(loaded.get(key, value)) for key, value in DEFAULT_INTENT.items()}


def parse_intent_text(contents: str) -> dict[str, bool]:
    parsed: dict[str, bool] = {}
    for line_number, raw_line in enumerate(contents.splitlines(), start=1):
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            continue

        content = raw_line.split("#", 1)[0].strip()
        if not content:
            continue
        if ":" not in content:
            raise IntentParseError(f"line {line_number}: expected `key: true` or `key: false`")

        key, value = content.split(":", 1)
        key = key.strip()
        value = value.strip()
        if not key:
            raise IntentParseError(f"line {line_number}: key cannot be empty")
        if ":" in value:
            raise IntentParseError(f"line {line_number}: nested values are not supported")

        normalized = value.lower()
        if normalized == "true":
            parsed[key] = True
        elif normalized == "false":
            parsed[key] = False
        else:
            raise IntentParseError(
                f"line {line_number}: value for `{key}` must be `true` or `false`"
            )
    return parsed


def default_intent_text() -> str:
    lines = [f"{key}: {'true' if value else 'false'}" for key, value in DEFAULT_INTENT.items()]
    return "\n".join(lines) + "\n"


def scaffold_instructions_text() -> str:
    return "\n".join(
        [
            "# IA Instructions",
            "",
            "Codex should run IA after generating or modifying code.",
            "If IA returns FAIL, Codex must stop and report drift.",
            "If IA returns PASS, Codex may continue.",
            "IA verifies declared intent against observed implementation.",
            "",
        ]
    )


def scaffold_powershell_text() -> str:
    return "\n".join(
        [
            "if (Get-Command ia -ErrorAction SilentlyContinue) {",
            "    ia check",
            "} elseif ($env:PYTHONPATH) {",
            "    python -m ia.cli check",
            "} else {",
            "    Write-Error 'IA is not installed and PYTHONPATH is not set.'",
            "    exit 2",
            "}",
            "",
        ]
    )


def scaffold_shell_text() -> str:
    return "\n".join(
        [
            "#!/usr/bin/env sh",
            "if command -v ia >/dev/null 2>&1; then",
            "  ia check",
            "elif [ -n \"${PYTHONPATH:-}\" ]; then",
            "  python -m ia.cli check",
            "else",
            "  echo 'IA is not installed and PYTHONPATH is not set.' >&2",
            "  exit 2",
            "fi",
            "",
        ]
    )


def normalize_canary_error(exc: Exception) -> str:
    name = exc.__class__.__name__
    message = str(exc).strip()
    if message:
        return f"{name}: {message}"
    return name


if __name__ == "__main__":
    raise SystemExit(main())
