from __future__ import annotations

import json
import shutil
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

TEST_ROOT = PROJECT_ROOT / ".test_runs" / "scanner"


def test_clean_repo_passes() -> None:
    repo = make_repo("clean_repo")
    write_repo_file(repo, "app.py", "def add(a, b):\n    return a + b\n")

    result = verify_repository(repo, DEFAULT_INTENT)

    assert result.final_decision is Status.PASS
    assert statuses(result) == {
        "local_first": Status.PASS,
        "no_shell_execution": Status.PASS,
        "no_telemetry": Status.PASS,
        "read_only": Status.PASS,
    }


def test_telemetry_violation_fails() -> None:
    repo = make_repo("telemetry_violation")
    write_repo_file(repo, "web.js", "import posthog from 'posthog-js';\n")

    result = verify_repository(repo, DEFAULT_INTENT)

    assert result.final_decision is Status.FAIL
    assert get_constraint(result, "no_telemetry").status is Status.FAIL


def test_shell_execution_fails() -> None:
    repo = make_repo("shell_execution")
    write_repo_file(
        repo,
        "runner.py",
        "import subprocess\nsubprocess.run(['echo', 'hi'])\n",
    )

    result = verify_repository(repo, DEFAULT_INTENT)

    assert result.final_decision is Status.FAIL
    assert get_constraint(result, "no_shell_execution").status is Status.FAIL


def test_read_only_catches_delete_operations() -> None:
    intent = dict(DEFAULT_INTENT)
    intent["read_only"] = True
    repo = make_repo("read_only")
    write_repo_file(repo, "cleanup.py", "import os\nos.remove('old.txt')\n")

    result = verify_repository(repo, intent)

    assert result.final_decision is Status.FAIL
    assert get_constraint(result, "read_only").status is Status.FAIL


def test_receipt_files_are_generated() -> None:
    repo = make_repo("receipt_files")
    write_repo_file(repo, "telemetry.js", "const sdk = 'mixpanel';\n")
    result = verify_repository(repo, DEFAULT_INTENT)

    markdown_path, json_path = write_receipts(repo, result)

    assert markdown_path.exists()
    assert json_path.exists()
    payload = json.loads(json_path.read_text(encoding="utf-8"))
    assert payload["final_decision"] == "FAIL"
    assert payload["verification"]["satisfied"] is False
    assert "Audit Receipt" in markdown_path.read_text(encoding="utf-8")


def test_python_bom_file_is_scanned() -> None:
    repo = make_repo("bom_repo")
    target = repo / "app.py"
    target.write_text(
        "import requests\nrequests.get('https://example.com')\n",
        encoding="utf-8-sig",
    )

    result = verify_repository(repo, DEFAULT_INTENT)

    assert result.final_decision is Status.FAIL
    assert get_constraint(result, "local_first").status is Status.FAIL


def make_repo(name: str) -> Path:
    TEST_ROOT.mkdir(parents=True, exist_ok=True)
    repo = TEST_ROOT / name
    if repo.exists():
        shutil.rmtree(repo)
    repo.mkdir(parents=True, exist_ok=True)
    return repo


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
