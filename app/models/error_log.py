"""SQLAlchemy model for ingested error logs and their triage results.

Schema overview (table: `error_logs`):
- Ingestion fields:
    * id: UUID primary key identifying the error event.
    * service_name: Originating service identifier.
    * endpoint: API endpoint where the error occurred.
    * stack_trace: Full error stack trace text.
    * request_metadata: Optional JSON payload with request context (headers, params, etc.).
    * occurred_at: Timestamp when error occurred at origin.
    * received_at: Timestamp when error was ingested.
- Triage lifecycle & resolution fields:
    * status: Current triage state ('pending', 'analyzing', 'triaged', or 'failed').
    * root_cause: Identified cause of failure.
    * affected_files: JSON list of files implicated in the error.
    * confidence: Confidence level of triage analysis.
    * suggested_fix: Description or instructions for fixing the error.
    * patch_diff: Proposed git patch diff.
    * pull_request_url: URL to an automatically opened PR, if created.
    * error_detail: Failure reasons or debug info if triage processing failed.
"""

import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, String, Text
from sqlalchemy.types import JSON

from app.core.database import Base


def _uuid() -> str:
    return str(uuid.uuid4())


def _now() -> datetime:
    return datetime.now(timezone.utc)


class ErrorLog(Base):
    """A single ingested API error, plus the triage results once processed."""

    __tablename__ = "error_logs"

    id = Column(String, primary_key=True, default=_uuid)
    service_name = Column(String, nullable=False)
    endpoint = Column(String, nullable=False)
    stack_trace = Column(Text, nullable=False)
    request_metadata = Column(JSON, nullable=True)
    occurred_at = Column(DateTime, nullable=False)
    received_at = Column(DateTime, default=_now)

    # Triage status: pending -> analyzing -> triaged | failed
    status = Column(String, default="pending")

    root_cause = Column(Text, nullable=True)
    affected_files = Column(JSON, nullable=True)
    confidence = Column(String, nullable=True)
    suggested_fix = Column(Text, nullable=True)
    patch_diff = Column(Text, nullable=True)
    pull_request_url = Column(String, nullable=True)
    error_detail = Column(Text, nullable=True)
