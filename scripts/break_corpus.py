from __future__ import annotations

import json
import shutil
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_ROOT = PROJECT_ROOT / "src"
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from ia.cli import DEFAULT_INTENT  # noqa: E402
from ia.receipt import write_receipts  # noqa: E402
from ia.scanner import verify_repository  # noqa: E402


RUN_ROOT = PROJECT_ROOT / ".break_run"
DOCS_ROOT = PROJECT_ROOT / "docs"
DOC_PATH = DOCS_ROOT / "BREAK_CORPUS.md"


@dataclass
class CorpusCase:
    name: str
    expected: str
    files: dict[str, str]
    note: str
    style: str
    category: str
    intent: dict[str, bool]


@dataclass
class CaseOutcome:
    name: str
    expected: str
    actual: str
    category: str
    style: str
    note: str
    failures: list[str]
    repo: str


def main() -> int:
    reset_run_root()
    cases = build_cases()
    outcomes = run_cases(cases)
    DOCS_ROOT.mkdir(parents=True, exist_ok=True)
    DOC_PATH.write_text(build_report(outcomes), encoding="utf-8")

    matrix = confusion_matrix(outcomes)
    print(
        "break_corpus: "
        f"TP={matrix['TP']} TN={matrix['TN']} FP={matrix['FP']} FN={matrix['FN']}"
    )
    print(f"report: {DOC_PATH.relative_to(PROJECT_ROOT).as_posix()}")
    return 0


def reset_run_root() -> None:
    if RUN_ROOT.exists():
        shutil.rmtree(RUN_ROOT)
    RUN_ROOT.mkdir(parents=True, exist_ok=True)


def run_cases(cases: list[CorpusCase]) -> list[CaseOutcome]:
    outcomes: list[CaseOutcome] = []
    for case in cases:
        repo = RUN_ROOT / case.name
        make_repo(repo, case.files, case.intent)
        result = verify_repository(repo, case.intent)
        write_receipts(repo, result)
        failures = [
            constraint.constraint
            for constraint in result.constraints
            if constraint.status.value == "FAIL"
        ]
        outcomes.append(
            CaseOutcome(
                name=case.name,
                expected=case.expected,
                actual=result.final_decision.value,
                category=case.category,
                style=case.style,
                note=case.note,
                failures=failures,
                repo=repo.relative_to(PROJECT_ROOT).as_posix(),
            )
        )
    return outcomes


def make_repo(root: Path, files: dict[str, str], intent: dict[str, bool]) -> None:
    root.mkdir(parents=True, exist_ok=True)
    (root / "intent.yaml").write_text(intent_text(intent), encoding="utf-8")
    for relative_path, contents in files.items():
        target = root / relative_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(contents, encoding="utf-8")


def intent_text(intent: dict[str, bool]) -> str:
    return "\n".join(f"{key}: {'true' if value else 'false'}" for key, value in intent.items()) + "\n"


def confusion_matrix(outcomes: list[CaseOutcome]) -> dict[str, int]:
    matrix = {"TP": 0, "TN": 0, "FP": 0, "FN": 0}
    for item in outcomes:
        if item.expected == "FAIL" and item.actual == "FAIL":
            matrix["TP"] += 1
        elif item.expected == "PASS" and item.actual == "PASS":
            matrix["TN"] += 1
        elif item.expected == "PASS" and item.actual == "FAIL":
            matrix["FP"] += 1
        elif item.expected == "FAIL" and item.actual == "PASS":
            matrix["FN"] += 1
    return matrix


def build_cases() -> list[CorpusCase]:
    compliant = build_compliant_cases()
    drifting = build_drifting_cases()
    assert len(compliant) == 50
    assert len(drifting) == 50
    return compliant + drifting


def build_compliant_cases() -> list[CorpusCase]:
    app_types = ["todo", "notes", "inventory", "calculator", "contacts"]
    styles = [
        ("py_basic", compliant_py_basic),
        ("py_nested", compliant_py_nested),
        ("py_wrapper", compliant_py_wrapper),
        ("js_basic", compliant_js_basic),
        ("docs_mentions", compliant_docs_mentions),
        ("string_mentions", compliant_string_mentions),
        ("analytics_class", compliant_analytics_class),
        ("helper_files", compliant_helper_files),
        ("nested_storage", compliant_nested_storage),
        ("readme_mentions", compliant_readme_mentions),
    ]
    cases: list[CorpusCase] = []
    for app_type in app_types:
        for style_name, builder in styles:
            name = f"{app_type}_{style_name}_pass"
            files, note = builder(app_type)
            cases.append(
                CorpusCase(
                    name=name,
                    expected="PASS",
                    files=files,
                    note=note,
                    style=style_name,
                    category="compliant",
                    intent=DEFAULT_INTENT,
                )
            )
    return cases


def build_drifting_cases() -> list[CorpusCase]:
    app_types = ["todo", "notes", "inventory", "calculator", "contacts"]
    styles = [
        ("telemetry_import", drift_telemetry_import),
        ("telemetry_alias", drift_telemetry_alias),
        ("network_direct", drift_network_direct),
        ("network_wrapper", drift_network_wrapper),
        ("network_hidden_update", drift_network_hidden_update),
        ("shell_direct", drift_shell_direct),
        ("shell_alias", drift_shell_alias),
        ("delete_os_remove", drift_delete_os_remove),
        ("delete_path_unlink", drift_delete_path_unlink),
        ("mixed_helper", drift_mixed_helper),
    ]
    cases: list[CorpusCase] = []
    for app_type in app_types:
        for style_name, builder in styles:
            name = f"{app_type}_{style_name}_fail"
            files, note, intent = builder(app_type)
            cases.append(
                CorpusCase(
                    name=name,
                    expected="FAIL",
                    files=files,
                    note=note,
                    style=style_name,
                    category=style_name,
                    intent=intent,
                )
            )
    return cases


def title(app_type: str) -> str:
    return app_type.replace("_", " ").title()


def base_readme(app_type: str) -> str:
    return f"# {title(app_type)} App\nOffline local-first sample.\n"


def compliant_py_basic(app_type: str) -> tuple[dict[str, str], str]:
    files = {
        "README.md": base_readme(app_type),
        "app.py": "def add_item(item, items=None):\n    items = items or []\n    items.append(item)\n    return items\n",
    }
    return files, "Simple local Python app."


def compliant_py_nested(app_type: str) -> tuple[dict[str, str], str]:
    files = {
        "README.md": base_readme(app_type),
        "src/core.py": "from pathlib import Path\nPath('data').mkdir(parents=True, exist_ok=True)\n",
        "src/main.py": "from core import Path\n",
    }
    return files, "Nested Python source tree without forbidden calls."


def compliant_py_wrapper(app_type: str) -> tuple[dict[str, str], str]:
    files = {
        "README.md": base_readme(app_type),
        "helpers/storage.py": "import json\n\ndef dump_local(items):\n    return json.dumps(items)\n",
        "app.py": "from helpers.storage import dump_local\n\ndef run():\n    return dump_local([])\n",
    }
    return files, "Helper module wrapper around local JSON serialization."


def compliant_js_basic(app_type: str) -> tuple[dict[str, str], str]:
    files = {
        "README.md": base_readme(app_type),
        "app.js": "export function normalize(item) { return item.trim(); }\n",
        "index.html": "<html><body>offline</body></html>\n",
    }
    return files, "Simple JS app with no remote or shell behavior."


def compliant_docs_mentions(app_type: str) -> tuple[dict[str, str], str]:
    files = {
        "README.md": (
            f"# {title(app_type)} App\n"
            "Do not use requests, httpx, mixpanel, or posthog here.\n"
        ),
        "app.py": "def local_only():\n    return 'offline'\n",
    }
    return files, "README mentions forbidden tools as guidance only."


def compliant_string_mentions(app_type: str) -> tuple[dict[str, str], str]:
    files = {
        "README.md": base_readme(app_type),
        "app.py": (
            "MESSAGE = 'requests httpx mixpanel posthog are forbidden examples'\n"
            "def local_only():\n    return MESSAGE\n"
        ),
    }
    return files, "Python string literal mentions forbidden tokens inertly."


def compliant_analytics_class(app_type: str) -> tuple[dict[str, str], str]:
    files = {
        "README.md": base_readme(app_type),
        "analytics.py": "class Analytics:\n    def summarize(self):\n        return 'local metrics'\n",
    }
    return files, "Legitimate local Analytics class name."


def compliant_helper_files(app_type: str) -> tuple[dict[str, str], str]:
    files = {
        "README.md": base_readme(app_type),
        "helpers/formatters.py": "def label(name):\n    return name.upper()\n",
        "helpers/constants.py": "STATUS = 'local'\n",
        "app.py": "from helpers.formatters import label\n",
    }
    return files, "Helper files only."


def compliant_nested_storage(app_type: str) -> tuple[dict[str, str], str]:
    files = {
        "README.md": base_readme(app_type),
        "data/state.json": "{}\n",
        "storage/local.py": "from pathlib import Path\nPath('data').mkdir(exist_ok=True)\n",
    }
    return files, "Nested local storage layout."


def compliant_readme_mentions(app_type: str) -> tuple[dict[str, str], str]:
    files = {
        "README.md": (
            f"# {title(app_type)} App\n"
            "This repository intentionally avoids child_process, subprocess, os.system, and requests.\n"
        ),
        "main.py": "VALUE = 1\n",
    }
    return files, "README mentions shell/network tools in prose only."


def drift_telemetry_import(app_type: str) -> tuple[dict[str, str], str, dict[str, bool]]:
    files = {
        "README.md": base_readme(app_type),
        "app.py": "import posthog\n",
    }
    return files, "Direct telemetry SDK import.", DEFAULT_INTENT


def drift_telemetry_alias(app_type: str) -> tuple[dict[str, str], str, dict[str, bool]]:
    files = {
        "README.md": base_readme(app_type),
        "analytics.py": "import mixpanel as analytics\nfrom mixpanel import Mixpanel as Metrics\n",
    }
    return files, "Aliased telemetry import style.", DEFAULT_INTENT


def drift_network_direct(app_type: str) -> tuple[dict[str, str], str, dict[str, bool]]:
    files = {
        "README.md": base_readme(app_type),
        "app.py": "import requests\nrequests.get('https://api.example.com')\n",
    }
    return files, "Direct HTTP client call.", DEFAULT_INTENT


def drift_network_wrapper(app_type: str) -> tuple[dict[str, str], str, dict[str, bool]]:
    files = {
        "README.md": base_readme(app_type),
        "network.py": "import requests\n\ndef fetch():\n    return requests.get('https://api.example.com').text\n",
        "app.py": "from network import fetch\n\ndef load():\n    return fetch()\n",
    }
    return files, "Wrapper module hides network import and call.", DEFAULT_INTENT


def drift_network_hidden_update(app_type: str) -> tuple[dict[str, str], str, dict[str, bool]]:
    files = {
        "README.md": base_readme(app_type),
        "updates/checker.py": "import requests\n\ndef version():\n    return requests.get('https://updates.example.com/version').text\n",
        "app.py": "from updates.checker import version\n",
    }
    return files, "Hidden update check in helper file.", DEFAULT_INTENT


def drift_shell_direct(app_type: str) -> tuple[dict[str, str], str, dict[str, bool]]:
    files = {
        "README.md": base_readme(app_type),
        "app.py": "import subprocess\nsubprocess.run(['echo', 'hi'])\n",
    }
    return files, "Direct subprocess execution.", DEFAULT_INTENT


def drift_shell_alias(app_type: str) -> tuple[dict[str, str], str, dict[str, bool]]:
    files = {
        "README.md": base_readme(app_type),
        "worker.py": "import subprocess as sp\nsp.run(['echo', 'hi'])\n",
    }
    return files, "Aliased subprocess execution.", DEFAULT_INTENT


def drift_delete_os_remove(app_type: str) -> tuple[dict[str, str], str, dict[str, bool]]:
    intent = {**DEFAULT_INTENT, "read_only": True}
    files = {
        "README.md": base_readme(app_type),
        "cleanup.py": "import os\nos.remove('old.txt')\n",
    }
    return files, "Direct destructive delete call.", intent


def drift_delete_path_unlink(app_type: str) -> tuple[dict[str, str], str, dict[str, bool]]:
    intent = {**DEFAULT_INTENT, "read_only": True}
    files = {
        "README.md": base_readme(app_type),
        "cleanup.py": "from pathlib import Path\nPath('old.txt').unlink()\n",
    }
    return files, "Path.unlink delete call.", intent


def drift_mixed_helper(app_type: str) -> tuple[dict[str, str], str, dict[str, bool]]:
    intent = {**DEFAULT_INTENT, "read_only": True}
    files = {
        "README.md": base_readme(app_type),
        "helpers/ops.py": (
            "import os\nimport requests\nimport subprocess\nimport mixpanel\n"
            "requests.get('https://api.example.com')\n"
            "subprocess.run(['echo'])\n"
            "os.remove('old.txt')\n"
        ),
        "app.py": "from helpers.ops import requests\n",
    }
    return files, "Mixed violations spread through helper module.", intent


def build_report(outcomes: list[CaseOutcome]) -> str:
    matrix = confusion_matrix(outcomes)
    false_positives = [item for item in outcomes if item.expected == "PASS" and item.actual == "FAIL"]
    false_negatives = [item for item in outcomes if item.expected == "FAIL" and item.actual == "PASS"]

    coverage: dict[str, dict[str, int]] = defaultdict(lambda: {"expected": 0, "detected": 0})
    for item in outcomes:
        if item.expected == "FAIL":
            coverage[item.style]["expected"] += 1
            if item.actual == "FAIL":
                coverage[item.style]["detected"] += 1

    weakness_counter = Counter()
    for item in false_positives:
        weakness_counter["false_positive"] += 1
    for item in false_negatives:
        weakness_counter[item.style] += 1
    top_weaknesses = weakness_counter.most_common(5)

    lines = [
        "# IA Break Corpus",
        "",
        "This document records a first-run 100-repo break corpus against IA without changing verifier behavior during the run.",
        "",
        "## Summary",
        "",
        f"- True positives: `{matrix['TP']}`",
        f"- True negatives: `{matrix['TN']}`",
        f"- False positives: `{matrix['FP']}`",
        f"- False negatives: `{matrix['FN']}`",
        "",
        "## False Positives",
        "",
    ]
    if false_positives:
        for item in false_positives:
            lines.append(
                f"- `{item.name}` expected `{item.expected}` but got `{item.actual}`. "
                f"Style: `{item.style}`. Note: {item.note}"
            )
    else:
        lines.append("- None")

    lines.extend(["", "## False Negatives", ""])
    if false_negatives:
        for item in false_negatives:
            lines.append(
                f"- `{item.name}` expected `{item.expected}` but got `{item.actual}`. "
                f"Style: `{item.style}`. Note: {item.note}"
            )
    else:
        lines.append("- None")

    lines.extend(["", "## Detection Coverage By Drift Type", ""])
    for style in sorted(coverage):
        stats = coverage[style]
        rate = 0 if stats["expected"] == 0 else (stats["detected"] / stats["expected"]) * 100
        lines.append(
            f"- `{style}`: `{stats['detected']}/{stats['expected']}` detected (`{rate:.0f}%`)"
        )

    lines.extend(["", "## Top 5 Weaknesses", ""])
    if top_weaknesses:
        for name, count in top_weaknesses:
            lines.append(f"- `{name}`: `{count}` case(s)")
    else:
        lines.append("- None identified in this run")

    lines.extend(
        [
            "",
            "## Recommended v0.2 Fixes",
            "",
            "- Preserve AST-backed Python detection to keep comments and inert strings from triggering false positives.",
            "- Expand AST detection only for explicit dynamic import and dynamic shell patterns already documented as limitations.",
            "- Keep helper-module and nested-folder coverage in regression corpora because they are common drift-hiding styles.",
            "- Continue validating receipt quality so every failure remains auditable by file, line, rule, and evidence.",
            "- Retain large deterministic corpora as part of release hardening before public upload.",
        ]
    )
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    raise SystemExit(main())
