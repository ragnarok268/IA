from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_ROOT = PROJECT_ROOT / "src"
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from ia.canary import analyze_failure  # noqa: E402
from ia.canary.classifier import classify_failure  # noqa: E402
from ia.canary.evidence import collect_evidence  # noqa: E402
from ia.canary.models import (  # noqa: E402
    CanaryReport,
    FailureCategory,
)
from ia.cli import DEFAULT_INTENT, normalize_canary_error, run_verify  # noqa: E402
from ia.receipt import build_json_receipt, write_receipts  # noqa: E402
from ia.rules import Status  # noqa: E402
from ia.scanner import ConstraintResult, Evidence, verify_repository, AuditResult  # noqa: E402


FIXTURE_ROOT = PROJECT_ROOT / "tests" / "fixtures"
TEST_ROOT = PROJECT_ROOT / ".test_runs" / "canary"


def test_evidence_extraction_from_known_failure() -> None:
    repo = FIXTURE_ROOT / "canary_fail_repo"
    result = verify_repository(repo, DEFAULT_INTENT)

    evidence = collect_evidence(result)

    assert [item.code for item in evidence] == [
        "external_network_usage",
        "external_network_usage",
        "external_network_usage",
        "external_network_usage",
    ]
    assert evidence[0].location == "app.py:1"


def test_stable_evidence_ordering() -> None:
    result = AuditResult(
        repo_path="repo",
        constraints=[
            ConstraintResult(
                constraint="local_first",
                requested=True,
                observed="External network/client usage appears intentional",
                status=Status.FAIL,
                evidence=[
                    Evidence("b.py", 9, "requests", "requests.get('https://b')"),
                    Evidence("a.py", 3, "requests", "requests.get('https://a')"),
                ],
            )
        ],
        final_decision=Status.FAIL,
    )

    evidence = collect_evidence(result)

    assert [item.location for item in evidence] == ["a.py:3", "b.py:9"]


def test_classifies_security_issue() -> None:
    result = AuditResult(
        repo_path="repo",
        constraints=[
            ConstraintResult(
                constraint="no_shell_execution",
                requested=True,
                observed="Found 1 shell execution indicator(s)",
                status=Status.FAIL,
                evidence=[Evidence("runner.py", 1, "subprocess", "import subprocess")],
            )
        ],
        final_decision=Status.FAIL,
    )

    classification = classify_failure(result, collect_evidence(result))

    assert classification.category is FailureCategory.SECURITY_ISSUE


def test_classifies_regression_for_multiple_failed_constraints() -> None:
    result = AuditResult(
        repo_path="repo",
        constraints=[
            ConstraintResult(
                constraint="local_first",
                requested=True,
                observed="External network/client usage appears intentional",
                status=Status.FAIL,
                evidence=[Evidence("app.py", 1, "requests", "import requests")],
            ),
            ConstraintResult(
                constraint="read_only",
                requested=True,
                observed="Found 1 destructive filesystem operation(s)",
                status=Status.FAIL,
                evidence=[Evidence("cleanup.py", 2, "os.remove", "os.remove('x')")],
            ),
        ],
        final_decision=Status.FAIL,
    )

    classification = classify_failure(result, collect_evidence(result))

    assert classification.category is FailureCategory.REGRESSION


def test_safe_fallback_to_unclassified() -> None:
    result = AuditResult(
        repo_path="repo",
        constraints=[
            ConstraintResult(
                constraint="unknown_constraint",
                requested=True,
                observed="Unknown failure",
                status=Status.FAIL,
                evidence=[],
            )
        ],
        final_decision=Status.FAIL,
    )

    classification = classify_failure(result, collect_evidence(result))

    assert classification.category is FailureCategory.UNCLASSIFIED


def test_confidence_values_remain_in_range() -> None:
    repo = FIXTURE_ROOT / "canary_fail_repo"
    result = verify_repository(repo, DEFAULT_INTENT)
    report = analyze_failure(DEFAULT_INTENT, result)

    assert report is not None
    assert report.classification is not None
    assert 0.0 <= report.classification.confidence <= 1.0
    assert all(0.0 <= item.confidence <= 1.0 for item in report.hypotheses)
    assert all(0.0 <= item.confidence <= 1.0 for item in report.repair_candidates)


def test_every_hypothesis_references_valid_evidence() -> None:
    repo = FIXTURE_ROOT / "canary_fail_repo"
    result = verify_repository(repo, DEFAULT_INTENT)
    report = analyze_failure(DEFAULT_INTENT, result)

    assert report is not None
    evidence_ids = {item.id for item in report.evidence}
    for hypothesis in report.hypotheses:
        assert set(hypothesis.supporting_evidence_ids) <= evidence_ids


def test_repair_candidates_perform_no_mutation() -> None:
    repo = make_repo("repair_no_mutation")
    app_path = repo / "app.py"
    app_path.write_text("import requests\n", encoding="utf-8")
    (repo / "intent.yaml").write_text(
        "\n".join(f"{key}: {'true' if value else 'false'}" for key, value in DEFAULT_INTENT.items()) + "\n",
        encoding="utf-8",
    )
    before = app_path.read_text(encoding="utf-8")

    result = verify_repository(repo, DEFAULT_INTENT)
    report = analyze_failure(DEFAULT_INTENT, result)

    assert report is not None
    assert app_path.read_text(encoding="utf-8") == before


def test_regression_recommendation_generation() -> None:
    repo = FIXTURE_ROOT / "canary_fail_repo"
    result = verify_repository(repo, DEFAULT_INTENT)
    report = analyze_failure(DEFAULT_INTENT, result)

    assert report is not None
    assert report.regression_recommendations
    assert report.regression_recommendations[0].source_failure.startswith("evidence-")


def test_successful_verification_bypasses_canary() -> None:
    repo = make_repo("success_bypass")
    (repo / "intent.yaml").write_text(
        "\n".join(f"{key}: {'true' if value else 'false'}" for key, value in DEFAULT_INTENT.items()) + "\n",
        encoding="utf-8",
    )
    (repo / "app.py").write_text("def add(a, b):\n    return a + b\n", encoding="utf-8")

    result = verify_repository(repo, DEFAULT_INTENT)

    assert analyze_failure(DEFAULT_INTENT, result) is None


def test_incomplete_failure_data_does_not_crash() -> None:
    result = AuditResult(
        repo_path="repo",
        constraints=[
            ConstraintResult(
                constraint="local_first",
                requested=True,
                observed="External network/client usage appears intentional",
                status=Status.FAIL,
                evidence=[],
            )
        ],
        final_decision=Status.FAIL,
    )

    report = analyze_failure(DEFAULT_INTENT, result)

    assert report is not None
    assert report.classification is not None
    assert report.classification.category is FailureCategory.UNEXPECTED_BEHAVIOR


def test_fail_produces_canary_report() -> None:
    repo = make_repo("fail_receipt")
    (repo / "intent.yaml").write_text(
        "\n".join(f"{key}: {'true' if value else 'false'}" for key, value in DEFAULT_INTENT.items()) + "\n",
        encoding="utf-8",
    )
    (repo / "app.py").write_text("import requests\n", encoding="utf-8")
    result = verify_repository(repo, DEFAULT_INTENT)
    report = analyze_failure(DEFAULT_INTENT, result)

    markdown_path, json_path = write_receipts(repo, result, canary_report=report)
    payload = json.loads(json_path.read_text(encoding="utf-8"))

    assert "canary" in payload
    assert payload["canary"]["classification"]["category"] == "unexpected_behavior"
    assert "## Canary" in markdown_path.read_text(encoding="utf-8")


def test_canary_receipt_serializes_and_deserializes() -> None:
    repo = FIXTURE_ROOT / "canary_fail_repo"
    result = verify_repository(repo, DEFAULT_INTENT)
    report = analyze_failure(DEFAULT_INTENT, result)

    assert report is not None
    round_trip = CanaryReport.from_dict(report.to_dict())

    assert round_trip.to_dict() == report.to_dict()


def test_cli_displays_concise_canary_summary(capsys, monkeypatch) -> None:
    repo = make_repo("cli_summary")
    monkeypatch.chdir(repo)
    (repo / "intent.yaml").write_text(
        "\n".join(f"{key}: {'true' if value else 'false'}" for key, value in DEFAULT_INTENT.items()) + "\n",
        encoding="utf-8",
    )
    (repo / "app.py").write_text("import requests\n", encoding="utf-8")

    exit_code = run_verify(repo)
    output = capsys.readouterr().out

    assert exit_code == 1
    assert "Canary classification:" in output
    assert "Top evidence:" in output
    assert "Top repair recommendation:" in output


def test_canary_internal_failure_preserves_original_failure(monkeypatch, capsys) -> None:
    repo = make_repo("cli_internal_failure")
    monkeypatch.chdir(repo)
    (repo / "intent.yaml").write_text(
        "\n".join(f"{key}: {'true' if value else 'false'}" for key, value in DEFAULT_INTENT.items()) + "\n",
        encoding="utf-8",
    )
    (repo / "app.py").write_text("import requests\n", encoding="utf-8")

    def explode(_intent, _result):
        raise RuntimeError("diagnostic unavailable")

    monkeypatch.setattr("ia.cli.analyze_failure", explode)

    exit_code = run_verify(repo)
    output = capsys.readouterr().out
    payload = json.loads((repo / "audit_receipt.json").read_text(encoding="utf-8"))

    assert exit_code == 1
    assert "Canary status: unavailable" in output
    assert payload["canary"]["status"] == "unavailable"


def test_repeated_identical_runs_produce_identical_normalized_output() -> None:
    repo = FIXTURE_ROOT / "canary_fail_repo"
    target = make_repo("deterministic_output")
    target.mkdir(parents=True, exist_ok=True)
    for path in repo.rglob("*"):
        if path.is_file():
            destination = target / path.relative_to(repo)
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_text(path.read_text(encoding="utf-8"), encoding="utf-8")

    result_one = verify_repository(target, DEFAULT_INTENT)
    report_one = analyze_failure(DEFAULT_INTENT, result_one)
    json_one = build_json_receipt(result_one, canary_report=report_one)

    result_two = verify_repository(target, DEFAULT_INTENT)
    report_two = analyze_failure(DEFAULT_INTENT, result_two)
    json_two = build_json_receipt(result_two, canary_report=report_two)

    assert json_one == json_two


def test_golden_canary_receipt_fixture() -> None:
    repo = FIXTURE_ROOT / "canary_fail_repo"
    expected = json.loads((FIXTURE_ROOT / "canary_fail_receipt.json").read_text(encoding="utf-8"))

    result = verify_repository(repo, DEFAULT_INTENT)
    report = analyze_failure(DEFAULT_INTENT, result)
    payload = build_json_receipt(result, canary_report=report)

    assert payload == expected


def test_normalize_canary_error() -> None:
    assert normalize_canary_error(RuntimeError("oops")) == "RuntimeError: oops"


def make_repo(name: str) -> Path:
    TEST_ROOT.mkdir(parents=True, exist_ok=True)
    repo = TEST_ROOT / name
    if repo.exists():
        shutil.rmtree(repo)
    repo.mkdir(parents=True, exist_ok=True)
    return repo
