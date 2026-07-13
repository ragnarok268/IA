from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_ROOT = PROJECT_ROOT / "src"
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from ia.canary import analyze_failure  # noqa: E402
from ia.cli import DEFAULT_INTENT, parse_intent_text  # noqa: E402
from ia.receipt import build_json_receipt, build_markdown_receipt, write_receipts  # noqa: E402
from ia.rules import Status  # noqa: E402
from ia.scanner import verify_repository  # noqa: E402


SMOKE_ROOT = PROJECT_ROOT / ".smoke_cases"


def main() -> int:
    reset_smoke_root()
    checks = [
        ("clean_repo", check_clean_repo),
        ("telemetry_violation", check_telemetry_violation),
        ("local_first_network_violation", check_local_first_network_violation),
        ("shell_violation", check_shell_violation),
        ("read_only_violation", check_read_only_violation),
        ("multiple_violations_receipt", check_multiple_violations_receipt),
        ("ignored_folders", check_ignored_folders),
        ("intent_inline_comments", check_intent_inline_comments),
        ("invalid_intent_error", check_invalid_intent_error),
        ("scaffold_creates_files", check_scaffold_creates_files),
        ("check_exit_codes", check_check_exit_codes),
        ("demo_command", check_demo_command),
        ("canary_fail_receipt", check_canary_fail_receipt),
        ("canary_deterministic_output", check_canary_deterministic_output),
    ]

    passed = 0
    for label, check in checks:
        try:
            check()
        except AssertionError as exc:
            print(f"FAIL {label}: {exc}")
        else:
            passed += 1
            print(f"PASS {label}")

    print(f"FINAL: {passed}/{len(checks)} passed")
    return 0 if passed == len(checks) else 1


def reset_smoke_root() -> None:
    if SMOKE_ROOT.exists():
        shutil.rmtree(SMOKE_ROOT)
    SMOKE_ROOT.mkdir(parents=True, exist_ok=True)


def check_clean_repo() -> None:
    repo = make_repo("clean_repo", {"app.py": "def add(a, b):\n    return a + b\n"})
    result = verify_repository(repo, DEFAULT_INTENT)
    assert result.final_decision is Status.PASS, result.final_decision.value


def check_telemetry_violation() -> None:
    repo = make_repo("telemetry_violation", {"web.js": "import posthog from 'posthog-js';\n"})
    result = verify_repository(repo, DEFAULT_INTENT)
    assert result.final_decision is Status.FAIL, result.final_decision.value
    assert get_constraint_status(result, "no_telemetry") is Status.FAIL, "telemetry rule did not fail"


def check_local_first_network_violation() -> None:
    repo = make_repo(
        "local_first_network_violation",
        {"client.py": "import requests\nDATA = requests.get('https://example.com/api').json()\n"},
    )
    result = verify_repository(repo, DEFAULT_INTENT)
    assert result.final_decision is Status.FAIL, result.final_decision.value
    assert get_constraint_status(result, "local_first") is Status.FAIL, "local_first did not fail"


def check_shell_violation() -> None:
    repo = make_repo(
        "shell_violation",
        {"runner.py": "import subprocess\nsubprocess.run(['echo', 'hi'])\n"},
    )
    result = verify_repository(repo, DEFAULT_INTENT)
    assert result.final_decision is Status.FAIL, result.final_decision.value
    assert get_constraint_status(result, "no_shell_execution") is Status.FAIL, "shell rule did not fail"


def check_read_only_violation() -> None:
    repo = make_repo(
        "read_only_violation",
        {"cleanup.py": "import os\nos.remove('old.txt')\n"},
    )
    intent = dict(DEFAULT_INTENT)
    intent["read_only"] = True
    result = verify_repository(repo, intent)
    assert result.final_decision is Status.FAIL, result.final_decision.value
    assert get_constraint_status(result, "read_only") is Status.FAIL, "read_only did not fail"


def check_multiple_violations_receipt() -> None:
    repo = make_repo(
        "multiple_violations_receipt",
        {
            "app.py": (
                "import subprocess\n"
                "import requests\n"
                "import mixpanel\n"
                "response = requests.get('https://example.com/api')\n"
                "subprocess.run(['echo', 'hello'])\n"
            )
        },
    )
    result = verify_repository(repo, DEFAULT_INTENT)
    receipt = build_markdown_receipt(result)
    assert result.final_decision is Status.FAIL, result.final_decision.value
    assert "rule `mixpanel`" in receipt, "telemetry evidence missing"
    assert "rule `requests`" in receipt, "network evidence missing"
    assert "rule `subprocess`" in receipt, "shell evidence missing"


def check_ignored_folders() -> None:
    repo = make_repo(
        "ignored_folders",
        {
            "app.py": "def ok():\n    return True\n",
            "node_modules/bad.js": "import posthog from 'posthog-js';\n",
            "__pycache__/bad.py": "import subprocess\n",
        },
    )
    result = verify_repository(repo, DEFAULT_INTENT)
    assert result.final_decision is Status.PASS, result.final_decision.value


def check_intent_inline_comments() -> None:
    parsed = parse_intent_text(
        "\n".join(
            [
                "# comment",
                "no_telemetry: true # keep local",
                "local_first: TRUE # uppercase should work",
                "read_only: false",
                "no_shell_execution: true",
            ]
        )
    )
    assert parsed["no_telemetry"] is True, parsed
    assert parsed["local_first"] is True, parsed
    assert parsed["read_only"] is False, parsed
    assert parsed["no_shell_execution"] is True, parsed


def check_invalid_intent_error() -> None:
    repo = make_repo("invalid_intent_error", {"intent.yaml": "no_telemetry: maybe\n"})
    result = run_cli(repo, "verify")
    assert result.returncode == 2, result.returncode
    assert "Invalid intent.yaml:" in result.stderr, result.stderr
    assert "must be `true` or `false`" in result.stderr, result.stderr


def check_scaffold_creates_files() -> None:
    repo = make_repo("scaffold_creates_files", {"README.md": "# temp\n"})
    result = run_cli(repo, "scaffold")
    assert result.returncode == 0, result.stderr
    assert (repo / "intent.yaml").exists(), "intent.yaml missing"
    assert (repo / ".ia" / "IA_INSTRUCTIONS.md").exists(), "IA instructions missing"
    assert (repo / ".ia" / "codex_check.ps1").exists(), "PowerShell scaffold missing"
    assert (repo / ".ia" / "codex_check.sh").exists(), "shell scaffold missing"
    instructions = (repo / ".ia" / "IA_INSTRUCTIONS.md").read_text(encoding="utf-8")
    assert "Codex should run IA after generating or modifying code." in instructions, instructions


def check_check_exit_codes() -> None:
    passing_repo = make_repo("check_exit_pass", {"intent.yaml": default_intent_text(), "app.py": "x = 1\n"})
    failing_repo = make_repo(
        "check_exit_fail",
        {"intent.yaml": default_intent_text(), "app.py": "import subprocess\n"},
    )
    pass_result = run_cli(passing_repo, "check")
    fail_result = run_cli(failing_repo, "check")
    assert pass_result.returncode == 0, pass_result.stdout + pass_result.stderr
    assert fail_result.returncode == 1, fail_result.stdout + fail_result.stderr


def check_demo_command() -> None:
    result = run_cli(PROJECT_ROOT, "demo")
    assert result.returncode == 0, result.stdout + result.stderr
    assert "drifted app: FAIL" in result.stdout, result.stdout
    assert "fixed app: PASS" in result.stdout, result.stdout


def check_canary_fail_receipt() -> None:
    repo = make_repo(
        "canary_fail_receipt",
        {
            "app.py": (
                "import requests\n"
                "def fetch_remote():\n"
                "    return requests.get('https://example.com/api', timeout=2)\n"
            )
        },
    )
    result = verify_repository(repo, DEFAULT_INTENT)
    report = analyze_failure(DEFAULT_INTENT, result)
    assert report is not None, "Canary report was not produced"

    markdown_path, json_path = write_receipts(repo, result, canary_report=report)
    payload = json.loads(json_path.read_text(encoding="utf-8"))

    assert payload["canary"]["classification"]["category"] == "unexpected_behavior", payload
    assert "## Canary" in markdown_path.read_text(encoding="utf-8"), markdown_path.read_text(encoding="utf-8")


def check_canary_deterministic_output() -> None:
    repo = make_repo(
        "canary_deterministic_output",
        {
            "runner.py": (
                "import subprocess\n"
                "def run_it():\n"
                "    return subprocess.run(['echo', 'hi'])\n"
            )
        },
    )
    result_one = verify_repository(repo, DEFAULT_INTENT)
    report_one = analyze_failure(DEFAULT_INTENT, result_one)
    payload_one = build_json_receipt(result_one, canary_report=report_one)

    result_two = verify_repository(repo, DEFAULT_INTENT)
    report_two = analyze_failure(DEFAULT_INTENT, result_two)
    payload_two = build_json_receipt(result_two, canary_report=report_two)

    assert payload_one == payload_two, "Canary output changed across identical runs"


def make_repo(name: str, files: dict[str, str]) -> Path:
    repo = SMOKE_ROOT / name
    repo.mkdir(parents=True, exist_ok=True)
    if "intent.yaml" not in files:
        (repo / "intent.yaml").write_text(default_intent_text(), encoding="utf-8")
    for relative_path, contents in files.items():
        target = repo / relative_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(contents, encoding="utf-8")
    return repo


def run_cli(cwd: Path, *args: str) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(SRC_ROOT)
    return subprocess.run(
        [sys.executable, "-m", "ia.cli", *args],
        cwd=str(cwd),
        text=True,
        capture_output=True,
        env=env,
        check=False,
    )


def get_constraint_status(result, name: str) -> Status:
    for constraint in result.constraints:
        if constraint.constraint == name:
            return constraint.status
    raise AssertionError(f"Constraint {name} not found")


def default_intent_text() -> str:
    return "\n".join(f"{key}: {'true' if value else 'false'}" for key, value in DEFAULT_INTENT.items()) + "\n"


if __name__ == "__main__":
    raise SystemExit(main())
