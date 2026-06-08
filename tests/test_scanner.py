from __future__ import annotations

import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_ROOT = PROJECT_ROOT / "src"
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from ia.cli import DEFAULT_INTENT  # noqa: E402
from ia.receipt import write_receipts  # noqa: E402
from ia.rules import Status  # noqa: E402
from ia.scanner import verify_repository  # noqa: E402


def test_clean_repo_passes(tmp_path: Path) -> None:
    write_repo_file(tmp_path, "app.py", "def add(a, b):\n    return a + b\n")

    result = verify_repository(tmp_path, DEFAULT_INTENT)

    assert result.final_decision is Status.PASS
    assert statuses(result) == {
        "local_first": Status.PASS,
        "no_shell_execution": Status.PASS,
        "no_telemetry": Status.PASS,
        "read_only": Status.PASS,
    }


def test_telemetry_violation_fails(tmp_path: Path) -> None:
    write_repo_file(tmp_path, "web.js", "import posthog from 'posthog-js';\n")

    result = verify_repository(tmp_path, DEFAULT_INTENT)

    assert result.final_decision is Status.FAIL
    assert get_constraint(result, "no_telemetry").status is Status.FAIL


def test_shell_execution_fails(tmp_path: Path) -> None:
    write_repo_file(
        tmp_path,
        "runner.py",
        "import subprocess\nsubprocess.run(['echo', 'hi'])\n",
    )

    result = verify_repository(tmp_path, DEFAULT_INTENT)

    assert result.final_decision is Status.FAIL
    assert get_constraint(result, "no_shell_execution").status is Status.FAIL


def test_read_only_catches_delete_operations(tmp_path: Path) -> None:
    intent = dict(DEFAULT_INTENT)
    intent["read_only"] = True
    write_repo_file(tmp_path, "cleanup.py", "import os\nos.remove('old.txt')\n")

    result = verify_repository(tmp_path, intent)

    assert result.final_decision is Status.FAIL
    assert get_constraint(result, "read_only").status is Status.FAIL


def test_receipt_files_are_generated(tmp_path: Path) -> None:
    write_repo_file(tmp_path, "telemetry.js", "const sdk = 'mixpanel';\n")
    result = verify_repository(tmp_path, DEFAULT_INTENT)

    markdown_path, json_path = write_receipts(tmp_path, result)

    assert markdown_path.exists()
    assert json_path.exists()
    payload = json.loads(json_path.read_text(encoding="utf-8"))
    assert payload["final_decision"] == "FAIL"
    assert "Audit Receipt" in markdown_path.read_text(encoding="utf-8")

def write_repo_file(root: Path, relative_path: str, contents: str) -> None:
    target = root / relative_path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(contents, encoding="utf-8")


def get_constraint(result, name: str):
    for constraint in result.constraints:
        if constraint.constraint == name:
            return constraint
    raise AssertionError(f"Constraint {name} not found")


def statuses(result) -> dict[str, Status]:
    return {constraint.constraint: constraint.status for constraint in result.constraints}
