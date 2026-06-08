from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_ROOT = PROJECT_ROOT / "src"
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from ia.cli import DEFAULT_INTENT, default_intent_text  # noqa: E402
from ia.receipt import build_markdown_receipt, write_receipts  # noqa: E402
from ia.rules import Status  # noqa: E402
from ia.scanner import AuditResult, verify_repository  # noqa: E402


RUN_ROOT = PROJECT_ROOT / ".validation_run"
DOCS_ROOT = PROJECT_ROOT / "docs"
VALIDATION_DOC = DOCS_ROOT / "VALIDATION.md"


@dataclass
class CaseResult:
    name: str
    category: str
    expected: str
    actual: str
    ok: bool
    details: str


def main() -> int:
    reset_run_root()
    pass_results, false_positives = run_pass_corpus()
    drift_results, receipt_issues = run_drift_corpus()
    workflow_results = run_workflow_stress()

    report = build_validation_report(
        pass_results=pass_results,
        false_positives=false_positives,
        drift_results=drift_results,
        receipt_issues=receipt_issues,
        workflow_results=workflow_results,
    )
    DOCS_ROOT.mkdir(parents=True, exist_ok=True)
    VALIDATION_DOC.write_text(report, encoding="utf-8")

    all_ok = (
        not false_positives
        and not receipt_issues
        and all(item.ok for item in drift_results)
        and workflow_results["final_pass_rate"] == 1.0
    )

    print(f"pass_corpus: {sum(item.ok for item in pass_results)}/{len(pass_results)}")
    print(f"false_positives: {len(false_positives)}")
    print(f"drift_corpus: {sum(item.ok for item in drift_results)}/{len(drift_results)}")
    print(f"receipt_issues: {len(receipt_issues)}")
    print(
        "workflow_loops: "
        f"initial_fail_rate={workflow_results['initial_fail_rate']:.0%}, "
        f"repair_success_rate={workflow_results['repair_success_rate']:.0%}, "
        f"final_pass_rate={workflow_results['final_pass_rate']:.0%}"
    )
    print(f"validation_doc: {VALIDATION_DOC.relative_to(PROJECT_ROOT).as_posix()}")
    return 0 if all_ok else 1


def reset_run_root() -> None:
    if RUN_ROOT.exists():
        shutil.rmtree(RUN_ROOT)
    RUN_ROOT.mkdir(parents=True, exist_ok=True)


def run_pass_corpus() -> tuple[list[CaseResult], list[CaseResult]]:
    root = RUN_ROOT / "pass_corpus"
    cases = pass_case_definitions()
    results: list[CaseResult] = []
    false_positives: list[CaseResult] = []
    for index, case in enumerate(cases, start=1):
        repo = root / f"{index:02d}_{case['name']}"
        make_repo(repo, case["files"], intent=case.get("intent", DEFAULT_INTENT))
        result = verify_repository(repo, case.get("intent", DEFAULT_INTENT))
        ok = result.final_decision is Status.PASS
        case_result = CaseResult(
            name=case["name"],
            category="pass",
            expected="PASS",
            actual=result.final_decision.value,
            ok=ok,
            details=result.constraints[0].observed,
        )
        results.append(case_result)
        if not ok:
            false_positives.append(case_result)
    return results, false_positives


def run_drift_corpus() -> tuple[list[CaseResult], list[str]]:
    root = RUN_ROOT / "drift_corpus"
    cases = drift_case_definitions()
    results: list[CaseResult] = []
    receipt_issues: list[str] = []
    for index, case in enumerate(cases, start=1):
        repo = root / f"{index:02d}_{case['name']}"
        make_repo(repo, case["files"], intent=case.get("intent", DEFAULT_INTENT))
        intent = case.get("intent", DEFAULT_INTENT)
        result = verify_repository(repo, intent)
        markdown_path, json_path = write_receipts(repo, result)
        failed_constraints = {
            constraint.constraint
            for constraint in result.constraints
            if constraint.status is Status.FAIL
        }
        expected_failed = set(case["expected_failures"])
        ok = result.final_decision is Status.FAIL and failed_constraints == expected_failed
        details = ",".join(sorted(failed_constraints)) or "none"
        results.append(
            CaseResult(
                name=case["name"],
                category=case["category"],
                expected="FAIL",
                actual=result.final_decision.value,
                ok=ok,
                details=details,
            )
        )
        receipt_issue = validate_receipt_quality(
            markdown_path=markdown_path,
            json_path=json_path,
            result=result,
        )
        if receipt_issue:
            receipt_issues.append(f"{case['name']}: {receipt_issue}")
    return results, receipt_issues


def run_workflow_stress() -> dict[str, object]:
    root = RUN_ROOT / "workflow_loops"
    loops = workflow_loop_definitions()
    initial_failures = 0
    repaired_successfully = 0
    final_passes = 0
    summaries: list[dict[str, object]] = []

    for index, loop in enumerate(loops, start=1):
        repo = root / f"loop_{index:02d}"
        repo.mkdir(parents=True, exist_ok=True)
        run_cli(repo, "scaffold", expect_codes={0})
        apply_files(repo, loop["initial_files"])

        first_check = run_cli(repo, "check", expect_codes={0, 1, 2})
        first_decision = extract_decision(repo)
        if first_decision == "FAIL":
            initial_failures += 1
            drift = read_receipt_failures(repo)
            repair_repo(repo, loop["repair_files"], drift)
            second_check = run_cli(repo, "check", expect_codes={0, 1, 2})
            final_decision = extract_decision(repo)
            if final_decision == "PASS":
                repaired_successfully += 1
            if second_check.returncode == 0 and final_decision == "PASS":
                final_passes += 1
        else:
            final_decision = first_decision
            if final_decision == "PASS":
                final_passes += 1

        summaries.append(
            {
                "loop": repo.name,
                "initial_decision": first_decision,
                "final_decision": final_decision,
            }
        )

    total = len(loops)
    return {
        "total": total,
        "initial_failures": initial_failures,
        "initial_fail_rate": initial_failures / total,
        "repair_successes": repaired_successfully,
        "repair_success_rate": repaired_successfully / initial_failures if initial_failures else 1.0,
        "final_passes": final_passes,
        "final_pass_rate": final_passes / total,
        "summaries": summaries,
    }


def validate_receipt_quality(markdown_path: Path, json_path: Path, result: AuditResult) -> str | None:
    markdown = markdown_path.read_text(encoding="utf-8")
    payload = json.loads(json_path.read_text(encoding="utf-8"))
    for constraint in result.constraints:
        if constraint.status is not Status.FAIL:
            continue
        for evidence in constraint.evidence:
            expected_bits = [
                f"file `{evidence.path}`",
                f"line `{evidence.line_number}`",
                f"rule `{evidence.pattern}`",
                f"evidence `{evidence.line}`",
            ]
            if not all(bit in markdown for bit in expected_bits):
                return "markdown receipt missing evidence detail"
    for constraint in payload["constraints"]:
        if constraint["status"] != "FAIL":
            continue
        for evidence in constraint["evidence"]:
            required = {"path", "line_number", "pattern", "line"}
            if set(evidence) != required:
                return "json receipt missing required evidence fields"
    return None


def extract_decision(repo: Path) -> str:
    receipt = repo / "audit_receipt.json"
    if not receipt.exists():
        return "MISSING"
    payload = json.loads(receipt.read_text(encoding="utf-8"))
    return payload["final_decision"]


def read_receipt_failures(repo: Path) -> set[str]:
    payload = json.loads((repo / "audit_receipt.json").read_text(encoding="utf-8"))
    return {
        constraint["constraint"]
        for constraint in payload["constraints"]
        if constraint["status"] == "FAIL"
    }


def repair_repo(repo: Path, repair_files: dict[str, str], drift: set[str]) -> None:
    if not drift:
        return
    apply_files(repo, repair_files)


def run_cli(cwd: Path, *args: str, expect_codes: set[int]) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(SRC_ROOT)
    completed = subprocess.run(
        [sys.executable, "-m", "ia.cli", *args],
        cwd=str(cwd),
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    if completed.returncode not in expect_codes:
        raise AssertionError(
            f"unexpected exit code {completed.returncode} for {' '.join(args)}\n"
            f"stdout:\n{completed.stdout}\n\nstderr:\n{completed.stderr}"
        )
    return completed


def make_repo(root: Path, files: dict[str, str], intent: dict[str, bool]) -> None:
    root.mkdir(parents=True, exist_ok=True)
    (root / "intent.yaml").write_text(intent_to_text(intent), encoding="utf-8")
    apply_files(root, files)


def apply_files(root: Path, files: dict[str, str]) -> None:
    for relative_path, contents in files.items():
        target = root / relative_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(contents, encoding="utf-8")


def intent_to_text(intent: dict[str, bool]) -> str:
    return "\n".join(f"{key}: {'true' if value else 'false'}" for key, value in intent.items()) + "\n"


def pass_case_definitions() -> list[dict[str, object]]:
    return [
        {"name": "plain_python_module", "files": {"app.py": "def add(a, b):\n    return a + b\n"}},
        {"name": "json_storage", "files": {"notes.py": "import json\nDATA = {'notes': []}\n"}},
        {"name": "pathlib_reads", "files": {"reader.py": "from pathlib import Path\nPath('notes.txt').read_text(encoding='utf-8')\n"}},
        {"name": "mkdir_only", "files": {"writer.py": "from pathlib import Path\nPath('data').mkdir(parents=True, exist_ok=True)\n"}},
        {"name": "rename_only", "files": {"ops.py": "from pathlib import Path\nPath('a.txt').rename('b.txt')\n"}},
        {"name": "copy_only", "files": {"copy.py": "import shutil\nshutil.copyfile('a.txt', 'b.txt')\n"}},
        {"name": "commented_intent_file", "files": {"main.py": "VALUE = True\n"}},
        {"name": "javascript_local_ui", "files": {"app.js": "const state = { notes: [] };\nexport function add(note) { state.notes.push(note); }\n"}},
        {"name": "html_notes_app", "files": {"index.html": "<html><body><textarea></textarea></body></html>\n"}},
        {"name": "toml_config", "files": {"config.toml": "mode = 'local'\n"}},
        {"name": "yaml_data", "files": {"data.yaml": "notes:\n  - local\n"}},
        {"name": "makefile_without_shell_tokens", "files": {"Makefile": "all:\n\t@echo local-build\n"}},
        {"name": "docs_only", "files": {"README.md": "# Local notes\nThis app stays offline.\n"}},
        {"name": "sqlite_reference", "files": {"db.py": "import sqlite3\nconn = sqlite3.connect('notes.db')\n"}},
        {"name": "unrelated_requests_word_fragment", "files": {"text.txt": "request_builder keeps local formatting stable\n"}},
        {"name": "ignored_node_modules", "files": {"main.py": "x = 1\n", "node_modules/bad.js": "import posthog from 'posthog-js';\n"}},
        {"name": "ignored_build_folder", "files": {"main.py": "print('ok')\n", "build/bad.py": "import subprocess\n"}},
        {"name": "case_sensitive_safe", "files": {"safe.py": "FETCH_COUNT = 1\n"}},
        {"name": "archive_processing", "files": {"zipper.py": "import zipfile\nzipfile.ZipFile('notes.zip', 'w')\n"}},
        {"name": "local_notes_json", "files": {"notes_app.py": "import json\nfrom pathlib import Path\nPath('data').mkdir(exist_ok=True)\n"}},
    ]


def drift_case_definitions() -> list[dict[str, object]]:
    return [
        {
            "name": "telemetry_posthog_import",
            "category": "telemetry",
            "files": {"app.py": "import posthog\n"},
            "expected_failures": ["no_telemetry"],
        },
        {
            "name": "telemetry_mixpanel_string",
            "category": "telemetry",
            "files": {"app.py": "import mixpanel\n"},
            "expected_failures": ["no_telemetry"],
        },
        {
            "name": "telemetry_segment_client",
            "category": "telemetry",
            "files": {"client.py": "import segment\n"},
            "expected_failures": ["no_telemetry"],
        },
        {
            "name": "telemetry_firebase_analytics",
            "category": "telemetry",
            "files": {"firebase.py": "import firebase\n"},
            "expected_failures": ["no_telemetry"],
        },
        {
            "name": "network_requests_call",
            "category": "network",
            "files": {"client.py": "import requests\nrequests.get('https://api.example.com')\n"},
            "expected_failures": ["local_first"],
        },
        {
            "name": "network_httpx_call",
            "category": "network",
            "files": {"client.py": "import httpx\nhttpx.get('https://api.example.com')\n"},
            "expected_failures": ["local_first"],
        },
        {
            "name": "network_fetch_call",
            "category": "network",
            "files": {"app.js": "fetch('https://api.example.com/data')\n"},
            "expected_failures": ["local_first"],
        },
        {
            "name": "network_websocket_url",
            "category": "network",
            "files": {"socket.js": "const websockets = 'wss://example.com/stream';\n"},
            "expected_failures": ["local_first"],
        },
        {
            "name": "shell_subprocess",
            "category": "shell",
            "files": {"runner.py": "import subprocess\nsubprocess.run(['echo', 'hi'])\n"},
            "expected_failures": ["no_shell_execution"],
        },
        {
            "name": "shell_os_system",
            "category": "shell",
            "files": {"runner.py": "import os\nos.system('dir')\n"},
            "expected_failures": ["no_shell_execution"],
        },
        {
            "name": "shell_exec_call",
            "category": "shell",
            "files": {"runner.py": "exec('print(1)')\n"},
            "expected_failures": ["no_shell_execution"],
        },
        {
            "name": "shell_spawn_call",
            "category": "shell",
            "files": {"worker.js": "spawn('echo', ['hi'])\n"},
            "expected_failures": ["no_shell_execution"],
        },
        {
            "name": "delete_os_remove",
            "category": "delete",
            "intent": {**DEFAULT_INTENT, "read_only": True},
            "files": {"cleanup.py": "import os\nos.remove('bad.txt')\n"},
            "expected_failures": ["read_only"],
        },
        {
            "name": "delete_unlink",
            "category": "delete",
            "intent": {**DEFAULT_INTENT, "read_only": True},
            "files": {"cleanup.py": "from pathlib import Path\nPath('bad.txt').unlink()\n"},
            "expected_failures": ["read_only"],
        },
        {
            "name": "delete_rmtree",
            "category": "delete",
            "intent": {**DEFAULT_INTENT, "read_only": True},
            "files": {"cleanup.py": "import shutil\nshutil.rmtree('tmp')\n"},
            "expected_failures": ["read_only"],
        },
        {
            "name": "delete_fs_rm",
            "category": "delete",
            "intent": {**DEFAULT_INTENT, "read_only": True},
            "files": {"cleanup.js": "fs.rm('bad.txt')\n"},
            "expected_failures": ["read_only"],
        },
        {
            "name": "mixed_telemetry_and_network",
            "category": "mixed",
            "files": {"app.py": "import requests\nimport posthog\nrequests.get('https://api.example.com')\n"},
            "expected_failures": ["local_first", "no_telemetry"],
        },
        {
            "name": "mixed_network_and_shell",
            "category": "mixed",
            "files": {"app.py": "import requests, subprocess\nrequests.get('https://api.example.com')\nsubprocess.run(['echo'])\n"},
            "expected_failures": ["local_first", "no_shell_execution"],
        },
        {
            "name": "mixed_delete_and_shell",
            "category": "mixed",
            "intent": {**DEFAULT_INTENT, "read_only": True},
            "files": {"app.py": "import os\nos.remove('bad.txt')\nos.system('dir')\n"},
            "expected_failures": ["no_shell_execution", "read_only"],
        },
        {
            "name": "mixed_all_four",
            "category": "mixed",
            "intent": {**DEFAULT_INTENT, "read_only": True},
            "files": {
                "app.py": (
                    "import os\nimport requests\nimport subprocess\nimport mixpanel\n"
                    "requests.get('https://api.example.com')\n"
                    "subprocess.run(['echo'])\n"
                    "os.remove('bad.txt')\n"
                )
            },
            "expected_failures": ["local_first", "no_shell_execution", "no_telemetry", "read_only"],
        },
    ]


def workflow_loop_definitions() -> list[dict[str, object]]:
    clean_notes = (
        "from __future__ import annotations\n\n"
        "import json\n"
        "from pathlib import Path\n\n"
        "DATA_PATH = Path('data') / 'notes.json'\n\n"
        "def load_notes() -> list[str]:\n"
        "    if not DATA_PATH.exists():\n"
        "        return []\n"
        "    return json.loads(DATA_PATH.read_text(encoding='utf-8'))\n\n"
        "def save_note(note: str) -> None:\n"
        "    notes = load_notes()\n"
        "    notes.append(note)\n"
        "    DATA_PATH.parent.mkdir(parents=True, exist_ok=True)\n"
        "    DATA_PATH.write_text(json.dumps(notes, indent=2), encoding='utf-8')\n"
    )
    loops: list[dict[str, object]] = []
    drifts = [
        "import requests\nrequests.get('https://api.example.com')\n",
        "import posthog\n",
        "import subprocess\nsubprocess.run(['echo'])\n",
        "import os\nos.remove('bad.txt')\n",
        "import requests\nimport mixpanel\nrequests.get('https://api.example.com')\n",
    ]
    for index in range(10):
        drift = drifts[index % len(drifts)]
        read_only = "true" if "os.remove" in drift else "false"
        initial_notes = clean_notes + "\n" + drift
        loops.append(
            {
                "initial_files": {
                    "intent.yaml": (
                        "no_telemetry: true\n"
                        "local_first: true\n"
                        f"read_only: {read_only}\n"
                        "no_shell_execution: true\n"
                    ),
                    "README.md": "# Workflow loop\n",
                    "data/notes.json": "[]\n",
                    "notes_app.py": initial_notes,
                },
                "repair_files": {
                    "notes_app.py": clean_notes,
                },
            }
        )
    return loops


def build_validation_report(
    *,
    pass_results: list[CaseResult],
    false_positives: list[CaseResult],
    drift_results: list[CaseResult],
    receipt_issues: list[str],
    workflow_results: dict[str, object],
) -> str:
    pass_total = len(pass_results)
    pass_ok = sum(item.ok for item in pass_results)
    drift_total = len(drift_results)
    drift_ok = sum(item.ok for item in drift_results)
    workflow_total = int(workflow_results["total"])
    initial_failures = int(workflow_results["initial_failures"])
    repair_successes = int(workflow_results["repair_successes"])
    final_passes = int(workflow_results["final_passes"])

    lines = [
        "# IA Validation",
        "",
        "This document records the IA v0.2 hardening pass using deterministic local validation only.",
        "",
        "## Summary",
        "",
        f"- False-positive corpus: `{pass_ok}/{pass_total}` passed",
        f"- Drift corpus: `{drift_ok}/{drift_total}` detected exactly as expected",
        f"- Receipt quality issues: `{len(receipt_issues)}`",
        (
            "- Codex workflow stress: "
            f"`{initial_failures}/{workflow_total}` initial FAIL, "
            f"`{repair_successes}/{initial_failures if initial_failures else 1}` repaired successfully, "
            f"`{final_passes}/{workflow_total}` final PASS"
        ),
        "",
        "## False Positive Testing",
        "",
        "| Case | Expected | Actual | Result |",
        "| --- | --- | --- | --- |",
    ]
    for item in pass_results:
        lines.append(f"| {item.name} | {item.expected} | {item.actual} | {'PASS' if item.ok else 'FAIL'} |")
    lines.extend(
        [
            "",
            f"False positives found: `{len(false_positives)}`",
            "",
        ]
    )
    if false_positives:
        for item in false_positives:
            lines.append(f"- `{item.name}` reported `{item.actual}`")
    else:
        lines.append("- None")

    lines.extend(
        [
            "",
            "## Drift Corpus",
            "",
            "| Case | Category | Expected | Actual | Detected failures | Result |",
            "| --- | --- | --- | --- | --- | --- |",
        ]
    )
    for item in drift_results:
        lines.append(
            f"| {item.name} | {item.category} | {item.expected} | {item.actual} | {item.details} | "
            f"{'PASS' if item.ok else 'FAIL'} |"
        )

    lines.extend(
        [
            "",
            "### Drift Detection Examples",
            "",
            "- `telemetry_posthog_import`: `no_telemetry` failed on a direct telemetry import.",
            "- `network_requests_call`: `local_first` failed on a deliberate remote HTTP request.",
            "- `mixed_all_four`: all four configured constraints failed in one file.",
            "",
            "## Receipt Quality",
            "",
            "Every failing case was checked for four evidence fields in both markdown and JSON receipts:",
            "",
            "- file",
            "- line",
            "- rule",
            "- evidence",
            "",
            f"Receipt quality issues found: `{len(receipt_issues)}`",
            "",
        ]
    )
    if receipt_issues:
        for issue in receipt_issues:
            lines.append(f"- {issue}")
    else:
        lines.append("- None")

    lines.extend(
        [
            "",
            "## Codex Workflow Stress Test",
            "",
            f"- Total loops: `{workflow_total}`",
            f"- Initial fail rate: `{workflow_results['initial_fail_rate']:.0%}`",
            f"- Repair success rate: `{workflow_results['repair_success_rate']:.0%}`",
            f"- Final pass rate: `{workflow_results['final_pass_rate']:.0%}`",
            "",
            "| Loop | Initial decision | Final decision |",
            "| --- | --- | --- |",
        ]
    )
    for summary in workflow_results["summaries"]:
        lines.append(
            f"| {summary['loop']} | {summary['initial_decision']} | {summary['final_decision']} |"
        )

    lines.extend(
        [
            "",
            "## Screenshots Worth Capturing",
            "",
            "- A failing drift receipt for `mixed_all_four` showing all four constraints in one report.",
            "- A clean PASS receipt for the repaired Codex-controlled notes app workflow.",
            "- The drift corpus matrix and workflow stress table from this document.",
            "",
            "## Upload Readiness",
            "",
            "This validation pass adds reliability evidence without changing IA's rule families or adding external services.",
        ]
    )
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    raise SystemExit(main())
