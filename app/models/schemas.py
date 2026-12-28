from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class LogIngestRequest(BaseModel):
    """Structured error log submitted by a client service."""

    service_name: str = Field(..., examples=["checkout-api"])
    endpoint: str = Field(..., examples=["POST /v1/orders"])
    stack_trace: str = Field(..., min_length=1)
    occurred_at: datetime
    request_metadata: dict[str, Any] | None = Field(
        default=None,
        description="Optional extra context: request payload, headers, user id, etc.",
    )


class LogIngestResponse(BaseModel):
    id: str
    status: str
    message: str = "Log ingested. Triage is running in the background."


class TriageAnalysis(BaseModel):
    """Structured result of an automated LLM error triage analysis."""

    root_cause: str = Field(..., description="Explanation of the identified root cause")
    affected_files: list[str] = Field(
        default_factory=list, description="List of source files relevant to the failure"
    )
    confidence: str = Field(
        default="medium", description="Qualitative confidence rating (high, medium, low)"
    )
    confidence_score: float = Field(
        default=0.5, ge=0.0, le=1.0, description="Confidence score between 0.0 and 1.0"
    )
    suggested_fix: str = Field(..., description="Recommended fix or code modification")
    patch_diff: str | None = Field(
        default=None, description="Optional code diff in unified patch format"
    )


class TriageResult(BaseModel):
    id: str
    service_name: str
    endpoint: str
    status: str
    root_cause: str | None = None
    affected_files: list[str] | None = None
    confidence: str | None = None
    confidence_score: float | None = Field(
        default=None, ge=0.0, le=1.0, description="Confidence score between 0.0 and 1.0"
    )
    suggested_fix: str | None = None
    patch_diff: str | None = None
    pull_request_url: str | None = None
    error_code: str | None = None
    error_detail: str | None = None
    occurred_at: datetime
    received_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TriageListResponse(BaseModel):
    total: int
    items: list[TriageResult]


def is_high_confidence(analysis: TriageAnalysis) -> bool:
    """Return True if the triage analysis confidence is high or score >= 0.8."""
    return analysis.confidence.lower() == "high" or analysis.confidence_score >= 0.8


def is_patch_available(result: TriageResult) -> bool:
    """Return True if a non-empty patch diff is available in the triage result."""
    return bool(result.patch_diff and result.patch_diff.strip())
