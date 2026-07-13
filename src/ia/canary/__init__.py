"""Deterministic failure diagnostics for internal-audit."""

from .analyzer import analyze_failure
from .models import (
    CanaryReport,
    DiagnosticHypothesis,
    EvidenceItem,
    FailureCategory,
    FailureClassification,
    RegressionRecommendation,
    RepairCandidate,
)

__all__ = [
    "CanaryReport",
    "DiagnosticHypothesis",
    "EvidenceItem",
    "FailureCategory",
    "FailureClassification",
    "RegressionRecommendation",
    "RepairCandidate",
    "analyze_failure",
]
