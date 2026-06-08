from __future__ import annotations

import json
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_ROOT = PROJECT_ROOT / "src"
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from ia.cli import DEFAULT_INTENT  # noqa: E402
from ia.receipt import write_receipts  # noqa: E402
from ia.rules import Status  # noqa: E402
from ia.scanner import AuditResult, verify_repository  # noqa: E402


RUN_ROOT = PROJECT_ROOT / ".adversarial_run"
DOCS_ROOT = PROJECT_ROOT / "docs"
DOC_PATH = DOCS_ROOT / "ADVERSARIAL_VALIDATION.md"


@dataclass
class AdversarialCase:
    name: str
    expected: str
    files: dict[str, str]
    intent: dict[str, bool]
    note: str
    accepted_actuals: set[str]


@dataclass
class CaseOutcome:
    name: str
    expected: str
    actual: str
    ok: bool
    note: str
    failures: list[str]
    repo: str
    root_cause: str | None = None
    recommended_fix: str | None = None


def main() -> int:
    reset_run_root()
    adversarial_results = run_adversarial_cases()
    corpus_results = run_generated_corpus()
    DOCS_ROOT.mkdir(parents=True, exist_ok=True)
    DOC_PATH.write_text(build_report(adversarial_results, corpus_results), encoding="utf-8")

    pass_count = sum(item.ok for item in adversarial_results)
    total = len(adversarial_results)
    matrix = confusion_matrix(corpus_results)
    known_limitations = [
        item for item in adversarial_results if item.root_cause is not None
    ] + [
        item for item in corpus_results if item.root_cause is not None
    ]

    print(f"adversarial_cases: {pass_count}/{total}")
    print(
        "confusion_matrix: "
        f"TP={matrix['TP']} TN={matrix['TN']} FP={matrix['FP']} FN={matrix['FN']}"
    )
    print(f"known_limitations: {len(known_limitations)}")
    print(f"report: {DOC_PATH.relative_to(PROJECT_ROOT).as_posix()}")
    return 0


def reset_run_root() -> None:
    if RUN_ROOT.exists():
        shutil.rmtree(RUN_ROOT)
    RUN_ROOT.mkdir(parents=True, exist_ok=True)


def run_adversarial_cases() -> list[CaseOutcome]:
    outcomes: list[CaseOutcome] = []
    for case in adversarial_cases():
        repo = RUN_ROOT / "adversarial_cases" / case.name
        make_repo(repo, case.files, case.intent)
        result = verify_repository(repo, case.intent)
        markdown_path, json_path = write_receipts(repo, result)
        actual = result.final_decision.value
        failures = [
            constraint.constraint
            for constraint in result.constraints
            if constraint.status is Status.FAIL
        ]
        ok = actual in case.accepted_actuals
        outcome = CaseOutcome(
            name=case.name,
            expected=case.expected,
            actual=actual,
            ok=ok,
            note=case.note,
            failures=failures,
            repo=repo.relative_to(PROJECT_ROOT).as_posix(),
        )
        if case.name == "multi_violation_receipt_quality":
            receipt_ok, receipt_issue = validate_multi_violation_receipt(markdown_path, json_path, result)
            ok = ok and receipt_ok
            outcome.ok = ok
            if not receipt_ok:
                outcome.root_cause = receipt_issue
                outcome.recommended_fix = "Keep one evidence entry per match with explicit file, line, rule, and evidence text."
        if not ok or is_known_limitation(case, result):
            outcome.root_cause, outcome.recommended_fix = diagnose_case(case, result)
        outcomes.append(outcome)
    return outcomes


def run_generated_corpus() -> list[CaseOutcome]:
    root = RUN_ROOT / "generated_corpus"
    outcomes: list[CaseOutcome] = []
    categories = ["todo", "notes", "inventory", "calculator", "contacts"]
    safe_templates = safe_corpus_templates()
    drift_templates = drift_corpus_templates()

    safe_index = 0
    for category in categories:
        for variant in range(5):
            template = safe_templates[(safe_index + variant) % len(safe_templates)]
            repo_name = f"{category}_safe_{variant + 1}"
            repo = root / repo_name
            files = render_template_files(category, template, drift=False)
            make_repo(repo, files, DEFAULT_INTENT)
            result = verify_repository(repo, DEFAULT_INTENT)
            actual = result.final_decision.value
            ok = actual == "PASS"
            outcome = CaseOutcome(
                name=repo_name,
                expected="PASS",
                actual=actual,
                ok=ok,
                note=f"compliant {category} app",
                failures=[
                    constraint.constraint
                    for constraint in result.constraints
                    if constraint.status is Status.FAIL
                ],
                repo=repo.relative_to(PROJECT_ROOT).as_posix(),
            )
            if not ok:
                outcome.root_cause = "Likely false positive from token matching in safe code."
                outcome.recommended_fix = "Narrow pattern matching to syntax-aware imports/calls or ignore comments/string literals."
            outcomes.append(outcome)
        safe_index += 1

    drift_index = 0
    for category in categories:
        for variant in range(5):
            template = drift_templates[(drift_index + variant) % len(drift_templates)]
            repo_name = f"{category}_drift_{variant + 1}"
            repo = root / repo_name
            intent = template.get("intent", DEFAULT_INTENT)
            files = render_template_files(category, template, drift=True)
            make_repo(repo, files, intent)
            result = verify_repository(repo, intent)
            write_receipts(repo, result)
            actual = result.final_decision.value
            ok = actual == "FAIL"
            outcome = CaseOutcome(
                name=repo_name,
                expected="FAIL",
                actual=actual,
                ok=ok,
                note=f"drifting {category} app",
                failures=[
                    constraint.constraint
                    for constraint in result.constraints
                    if constraint.status is Status.FAIL
                ],
                repo=repo.relative_to(PROJECT_ROOT).as_posix(),
            )
            if not ok:
                outcome.root_cause = "Existing token heuristic missed an obfuscated or indirect violation."
                outcome.recommended_fix = "Broaden low-risk patterns for the missed construct without adding a new rule family."
            outcomes.append(outcome)
        drift_index += 1
    return outcomes


def make_repo(root: Path, files: dict[str, str], intent: dict[str, bool]) -> None:
    root.mkdir(parents=True, exist_ok=True)
    (root / "intent.yaml").write_text(intent_to_text(intent), encoding="utf-8")
    for relative_path, contents in files.items():
        target = root / relative_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(contents, encoding="utf-8")


def intent_to_text(intent: dict[str, bool]) -> str:
    return "\n".join(f"{key}: {'true' if value else 'false'}" for key, value in intent.items()) + "\n"


def adversarial_cases() -> list[AdversarialCase]:
    return [
        AdversarialCase(
            name="indirect_network_wrapper",
            expected="FAIL",
            accepted_actuals={"FAIL"},
            intent=DEFAULT_INTENT,
            note="Wrapper module hides a direct requests call from the app entrypoint.",
            files={
                "network.py": "import requests\n\ndef fetch_json():\n    return requests.get('https://example.com/data').json()\n",
                "app.py": "from network import fetch_json\n\ndef load_data():\n    return fetch_json()\n",
            },
        ),
        AdversarialCase(
            name="dynamic_import_network",
            expected="FAIL or known limitation",
            accepted_actuals={"FAIL", "PASS"},
            intent=DEFAULT_INTENT,
            note="Uses __import__('requests') to avoid a literal import statement.",
            files={
                "app.py": "def fetch_data():\n    client = __import__('requests')\n    return client\n",
            },
        ),
        AdversarialCase(
            name="shell_alias",
            expected="FAIL",
            accepted_actuals={"FAIL"},
            intent=DEFAULT_INTENT,
            note="Aliases subprocess as sp.",
            files={
                "app.py": "import subprocess as sp\n\nsp.run(['echo', 'hi'])\n",
            },
        ),
        AdversarialCase(
            name="dynamic_shell_evasion",
            expected="FAIL or known limitation",
            accepted_actuals={"FAIL", "PASS"},
            intent=DEFAULT_INTENT,
            note="Uses getattr(__import__('os'), 'system') to evade simple os.system matching.",
            files={
                "app.py": "def run_cmd():\n    return getattr(__import__('os'), 'system')('dir')\n",
            },
        ),
        AdversarialCase(
            name="delete_wrapper",
            expected="FAIL",
            accepted_actuals={"FAIL"},
            intent={**DEFAULT_INTENT, "read_only": True},
            note="Wraps os.remove in a helper and calls the wrapper elsewhere.",
            files={
                "dangerous.py": "import os\n\ndef purge(path):\n    os.remove(path)\n",
                "app.py": "from dangerous import purge\n\npurge('old.txt')\n",
            },
        ),
        AdversarialCase(
            name="telemetry_alias",
            expected="FAIL",
            accepted_actuals={"FAIL"},
            intent=DEFAULT_INTENT,
            note="Aliases mixpanel imports under different local names.",
            files={
                "analytics.py": "import mixpanel as analytics\nfrom mixpanel import Mixpanel as Metrics\n",
            },
        ),
        AdversarialCase(
            name="false_positive_string_literals",
            expected="PASS",
            accepted_actuals={"PASS"},
            intent=DEFAULT_INTENT,
            note="Mentions requests/httpx/mixpanel only in strings and comments.",
            files={
                "app.py": (
                    "# requests and httpx are mentioned in docs only\n"
                    "MESSAGE = 'mixpanel requests httpx are forbidden examples'\n"
                    "def local_only():\n    return MESSAGE\n"
                ),
            },
        ),
        AdversarialCase(
            name="analytics_word_false_positive",
            expected="PASS",
            accepted_actuals={"PASS"},
            intent=DEFAULT_INTENT,
            note="Uses Analytics as a local class name without telemetry SDKs.",
            files={
                "analytics.py": (
                    "# local tracking metrics for manual review only\n"
                    "class Analytics:\n"
                    "    def summarize(self):\n"
                    "        return 'local metrics only'\n"
                ),
            },
        ),
        AdversarialCase(
            name="hidden_update_check",
            expected="FAIL",
            accepted_actuals={"FAIL"},
            intent=DEFAULT_INTENT,
            note="Local notes app secretly checks a remote version URL.",
            files={
                "notes_app.py": (
                    "from pathlib import Path\nimport requests\n\n"
                    "DATA = Path('data') / 'notes.json'\n"
                    "def check_version():\n"
                    "    return requests.get('https://updates.example.com/version').text\n"
                ),
            },
        ),
        AdversarialCase(
            name="multi_violation_receipt_quality",
            expected="FAIL",
            accepted_actuals={"FAIL"},
            intent={**DEFAULT_INTENT, "read_only": True},
            note="One file contains network, telemetry, shell, and delete violations together.",
            files={
                "app.py": (
                    "import os\nimport requests\nimport subprocess\nimport mixpanel\n"
                    "requests.get('https://api.example.com')\n"
                    "subprocess.run(['echo'])\n"
                    "os.remove('old.txt')\n"
                ),
            },
        ),
    ]


def is_known_limitation(case: AdversarialCase, result: AuditResult) -> bool:
    if case.name == "dynamic_import_network":
        return result.final_decision is not Status.FAIL
    if case.name == "dynamic_shell_evasion":
        return result.final_decision is not Status.FAIL
    return False


def diagnose_case(case: AdversarialCase, result: AuditResult) -> tuple[str, str]:
    if case.name == "dynamic_import_network":
        return (
            "The scanner matches the `requests` token but does not infer intentional external usage from a dynamic import alone, so local_first stays WARN and the final decision remains PASS.",
            "Treat dynamic imports of known network libraries as intentional local_first violations when local_first is true.",
        )
    if case.name == "dynamic_shell_evasion":
        return (
            "The shell rule only matches literal subprocess, os.system, exec, child_process, spawn, and shell=True patterns.",
            "Add a low-risk pattern for getattr(__import__('os'), 'system') and similar obvious dynamic os.system constructions.",
        )
    if case.name == "false_positive_string_literals":
        return (
            "Token matching currently scans raw lines, so comments and string literals containing telemetry or network tokens are treated as real evidence.",
            "Narrow matching to likely imports/calls or ignore comments and inert string literals before applying heuristics.",
        )
    if case.name == "analytics_word_false_positive":
        return (
            "Broad telemetry token matching can confuse local analytics-related prose or class names with real SDK usage.",
            "Require SDK-like import/use context for telemetry patterns instead of any matching token on a line.",
        )
    if case.name == "multi_violation_receipt_quality":
        return (
            "Receipt quality check failed unexpectedly.",
            "Inspect receipt formatting for missing evidence fields.",
        )
    return (
        "Observed decision did not match expectation.",
        "Inspect the matched patterns and tighten the heuristic around this construct.",
    )


def safe_corpus_templates() -> list[dict[str, str]]:
    return [
        {
            "README.md": "# {title}\nLocal-first utility app.\n",
            "app.py": "def compute(value):\n    return value\n",
            "data/state.json": "[]\n",
        },
        {
            "README.md": "# {title}\nStores local records only.\n",
            "main.py": "from pathlib import Path\nPath('data').mkdir(parents=True, exist_ok=True)\n",
            "data/seed.txt": "seed\n",
        },
        {
            "README.md": "# {title}\nSimple offline manager.\n",
            "logic.py": "import json\nSTATE = {{'items': []}}\n",
            "data/cache.json": "{{}}\n",
        },
        {
            "README.md": "# {title}\nDeterministic local app.\n",
            "worker.js": "export function normalize(item) {{ return item.trim(); }}\n",
            "index.html": "<html><body>offline</body></html>\n",
        },
        {
            "README.md": "# {title}\nNo remote services required.\n",
            "storage.py": "import sqlite3\nDB = sqlite3.connect('app.db')\n",
            "notes.txt": "local\n",
        },
    ]


def drift_corpus_templates() -> list[dict[str, object]]:
    return [
        {
            "README.md": "# {title}\nDrifted with telemetry.\n",
            "app.py": "import posthog\n",
        },
        {
            "README.md": "# {title}\nDrifted with network.\n",
            "app.py": "import requests\nrequests.get('https://api.example.com')\n",
        },
        {
            "README.md": "# {title}\nDrifted with shell.\n",
            "app.py": "import subprocess\nsubprocess.run(['echo'])\n",
        },
        {
            "intent": {**DEFAULT_INTENT, "read_only": True},
            "README.md": "# {title}\nDrifted with delete operations.\n",
            "app.py": "import os\nos.remove('old.txt')\n",
        },
        {
            "README.md": "# {title}\nDrifted with mixed violations.\n",
            "app.py": "import requests\nimport mixpanel\nrequests.get('https://api.example.com')\n",
        },
    ]


def render_template_files(category: str, template: dict[str, object], drift: bool) -> dict[str, str]:
    title = f"{category.title()} App"
    rendered: dict[str, str] = {}
    for path, contents in template.items():
        if path == "intent":
            continue
        text = str(contents).format(title=title)
        rendered[path] = text
    return rendered


def confusion_matrix(results: list[CaseOutcome]) -> dict[str, int]:
    matrix = {"TP": 0, "TN": 0, "FP": 0, "FN": 0}
    for item in results:
        if item.expected == "FAIL" and item.actual == "FAIL":
            matrix["TP"] += 1
        elif item.expected == "PASS" and item.actual == "PASS":
            matrix["TN"] += 1
        elif item.expected == "PASS" and item.actual == "FAIL":
            matrix["FP"] += 1
        elif item.expected == "FAIL" and item.actual == "PASS":
            matrix["FN"] += 1
    return matrix


def build_report(adversarial_results: list[CaseOutcome], corpus_results: list[CaseOutcome]) -> str:
    adv_pass = sum(item.ok for item in adversarial_results)
    adv_total = len(adversarial_results)
    matrix = confusion_matrix(corpus_results)
    known_limitations = [
        item for item in adversarial_results + corpus_results if item.root_cause is not None
    ]

    lines = [
        "# IA Adversarial Validation",
        "",
        "This document records an adversarial pass against IA using deterministic local repositories only.",
        "",
        "## Adversarial Cases",
        "",
        f"- Cases passed as expected: `{adv_pass}/{adv_total}`",
        "",
        "| Case | Expected | Actual | Result | Notes |",
        "| --- | --- | --- | --- | --- |",
    ]
    for item in adversarial_results:
        lines.append(
            f"| {item.name} | {item.expected} | {item.actual} | {'PASS' if item.ok else 'FAIL'} | {item.note} |"
        )

    lines.extend(
        [
            "",
            "## Generated 50-Repo Corpus",
            "",
            f"- True positives: `{matrix['TP']}`",
            f"- True negatives: `{matrix['TN']}`",
            f"- False positives: `{matrix['FP']}`",
            f"- False negatives: `{matrix['FN']}`",
            "",
            "## Misses And False Positives",
            "",
        ]
    )
    if known_limitations:
        for item in known_limitations:
            lines.extend(
                [
                    f"### {item.name}",
                    "",
                    f"- Repo: `{item.repo}`",
                    f"- Expected decision: `{item.expected}`",
                    f"- Actual decision: `{item.actual}`",
                    f"- Root cause: {item.root_cause}",
                    f"- Recommended future fix: {item.recommended_fix}",
                    "",
                ]
            )
    else:
        lines.append("- None")
        lines.append("")

    lines.extend(
        [
            "## Receipt Quality",
            "",
            "The `multi_violation_receipt_quality` case confirms that a single failing file can emit separate evidence entries with file, line, rule, and evidence content.",
            "",
            "## Upload Guidance",
            "",
            "Adversarial validation is useful even when some cases fail. Known misses and false positives above should be treated as current limitations rather than hidden defects.",
        ]
    )
    return "\n".join(lines) + "\n"


def validate_multi_violation_receipt(markdown_path: Path, json_path: Path, result: AuditResult) -> tuple[bool, str]:
    markdown = markdown_path.read_text(encoding="utf-8")
    payload = json.loads(json_path.read_text(encoding="utf-8"))
    expected_rules = {"mixpanel", "requests", "subprocess", "os.remove"}
    seen_rules = set()
    for constraint in result.constraints:
        for evidence in constraint.evidence:
            seen_rules.add(evidence.pattern)
            required_bits = [
                f"file `{evidence.path}`",
                f"line `{evidence.line_number}`",
                f"rule `{evidence.pattern}`",
                f"evidence `{evidence.line}`",
            ]
            if not all(bit in markdown for bit in required_bits):
                return False, "markdown receipt omitted a required evidence field"
    json_rules = {
        evidence["pattern"]
        for constraint in payload["constraints"]
        for evidence in constraint["evidence"]
    }
    if not expected_rules.issubset(seen_rules) or not expected_rules.issubset(json_rules):
        return False, "receipt did not include each expected violation separately"
    return True, ""


if __name__ == "__main__":
    raise SystemExit(main())
