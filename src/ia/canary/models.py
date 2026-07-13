"""Typed, serializable models for Canary diagnostics."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Iterable, Mapping


class FailureCategory(str, Enum):
    MISSING_IMPLEMENTATION = "missing_implementation"
    PARTIAL_IMPLEMENTATION = "partial_implementation"
    UNEXPECTED_BEHAVIOR = "unexpected_behavior"
    INTENT_AMBIGUITY = "intent_ambiguity"
    CONFIGURATION_ISSUE = "configuration_issue"
    DEPENDENCY_MISMATCH = "dependency_mismatch"
    REGRESSION = "regression"
    SECURITY_ISSUE = "security_issue"
    PERFORMANCE_ISSUE = "performance_issue"
    DOCUMENTATION_MISMATCH = "documentation_mismatch"
    UNCLASSIFIED = "unclassified"


@dataclass(frozen=True)
class EvidenceItem:
    id: str
    code: str
    summary: str
    source: str
    location: str | None = None
    expected: str | None = None
    observed: str | None = None
    severity: str = "unknown"

    def to_dict(self) -> dict[str, object]:
        data: dict[str, object] = {
            "id": self.id,
            "code": self.code,
            "summary": self.summary,
            "source": self.source,
            "severity": self.severity,
        }
        if self.location is not None:
            data["location"] = self.location
        if self.expected is not None:
            data["expected"] = self.expected
        if self.observed is not None:
            data["observed"] = self.observed
        return data

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> "EvidenceItem":
        return cls(
            id=str(data["id"]),
            code=str(data["code"]),
            summary=str(data["summary"]),
            source=str(data["source"]),
            location=_optional_str(data.get("location")),
            expected=_optional_str(data.get("expected")),
            observed=_optional_str(data.get("observed")),
            severity=str(data.get("severity", "unknown")),
        )


@dataclass(frozen=True)
class FailureClassification:
    category: FailureCategory
    confidence: float
    reasons: list[str]

    def to_dict(self) -> dict[str, object]:
        return {
            "category": self.category.value,
            "confidence": round(self.confidence, 2),
            "reasons": list(self.reasons),
        }

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> "FailureClassification":
        return cls(
            category=FailureCategory(str(data["category"])),
            confidence=_required_float(data["confidence"]),
            reasons=_str_list(data.get("reasons")),
        )


@dataclass(frozen=True)
class DiagnosticHypothesis:
    id: str
    summary: str
    confidence: float
    supporting_evidence_ids: list[str]
    assumptions: list[str]

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "summary": self.summary,
            "confidence": round(self.confidence, 2),
            "supporting_evidence_ids": list(self.supporting_evidence_ids),
            "assumptions": list(self.assumptions),
        }

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> "DiagnosticHypothesis":
        return cls(
            id=str(data["id"]),
            summary=str(data["summary"]),
            confidence=_required_float(data["confidence"]),
            supporting_evidence_ids=_str_list(data.get("supporting_evidence_ids")),
            assumptions=_str_list(data.get("assumptions")),
        )


@dataclass(frozen=True)
class RepairCandidate:
    id: str
    summary: str
    scope: str
    risk: str
    confidence: float
    affected_locations: list[str]
    prerequisites: list[str]
    verification_action: str

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "summary": self.summary,
            "scope": self.scope,
            "risk": self.risk,
            "confidence": round(self.confidence, 2),
            "affected_locations": list(self.affected_locations),
            "prerequisites": list(self.prerequisites),
            "verification_action": self.verification_action,
        }

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> "RepairCandidate":
        return cls(
            id=str(data["id"]),
            summary=str(data["summary"]),
            scope=str(data["scope"]),
            risk=str(data["risk"]),
            confidence=_required_float(data["confidence"]),
            affected_locations=_str_list(data.get("affected_locations")),
            prerequisites=_str_list(data.get("prerequisites")),
            verification_action=str(data["verification_action"]),
        )


@dataclass(frozen=True)
class RegressionRecommendation:
    id: str
    description: str
    source_failure: str
    suggested_assertion: str
    scope: str

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "description": self.description,
            "source_failure": self.source_failure,
            "suggested_assertion": self.suggested_assertion,
            "scope": self.scope,
        }

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> "RegressionRecommendation":
        return cls(
            id=str(data["id"]),
            description=str(data["description"]),
            source_failure=str(data["source_failure"]),
            suggested_assertion=str(data["suggested_assertion"]),
            scope=str(data["scope"]),
        )


@dataclass(frozen=True)
class CanaryReport:
    schema_version: str = "1"
    status: str = "available"
    classification: FailureClassification | None = None
    evidence: list[EvidenceItem] = field(default_factory=list)
    hypotheses: list[DiagnosticHypothesis] = field(default_factory=list)
    repair_candidates: list[RepairCandidate] = field(default_factory=list)
    regression_recommendations: list[RegressionRecommendation] = field(default_factory=list)
    reason: str | None = None

    def to_dict(self) -> dict[str, object]:
        data: dict[str, object] = {
            "schema_version": self.schema_version,
            "status": self.status,
        }
        if self.reason is not None:
            data["reason"] = self.reason
        if self.classification is not None:
            data["classification"] = self.classification.to_dict()
        if self.evidence:
            data["evidence"] = [item.to_dict() for item in self.evidence]
        if self.hypotheses:
            data["hypotheses"] = [item.to_dict() for item in self.hypotheses]
        if self.repair_candidates:
            data["repair_candidates"] = [item.to_dict() for item in self.repair_candidates]
        if self.regression_recommendations:
            data["regression_recommendations"] = [item.to_dict() for item in self.regression_recommendations]
        return data

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> "CanaryReport":
        classification_data = data.get("classification")
        return cls(
            schema_version=str(data.get("schema_version", "1")),
            status=str(data.get("status", "available")),
            classification=(
                FailureClassification.from_dict(_as_dict(classification_data))
                if isinstance(classification_data, Mapping)
                else None
            ),
            evidence=[
                EvidenceItem.from_dict(_as_dict(item))
                for item in _as_list(data.get("evidence"))
                if isinstance(item, Mapping)
            ],
            hypotheses=[
                DiagnosticHypothesis.from_dict(_as_dict(item))
                for item in _as_list(data.get("hypotheses"))
                if isinstance(item, Mapping)
            ],
            repair_candidates=[
                RepairCandidate.from_dict(_as_dict(item))
                for item in _as_list(data.get("repair_candidates"))
                if isinstance(item, Mapping)
            ],
            regression_recommendations=[
                RegressionRecommendation.from_dict(_as_dict(item))
                for item in _as_list(data.get("regression_recommendations"))
                if isinstance(item, Mapping)
            ],
            reason=_optional_str(data.get("reason")),
        )


def _optional_str(value: object) -> str | None:
    if value is None:
        return None
    return str(value)


def _required_float(value: object) -> float:
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        return float(value)
    raise TypeError(f"Expected a numeric confidence value, got {type(value).__name__}")


def _str_list(value: object) -> list[str]:
    if not isinstance(value, Iterable) or isinstance(value, (str, bytes, bytearray)):
        return []
    return [str(item) for item in value]


def _as_list(value: object) -> list[object]:
    if not isinstance(value, list):
        return []
    return value


def _as_dict(value: object) -> dict[str, object]:
    if not isinstance(value, Mapping):
        return {}
    return {str(key): item for key, item in value.items()}
