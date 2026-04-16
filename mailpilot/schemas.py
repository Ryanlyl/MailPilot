from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass(slots=True)
class MailMessage:
    id: str
    thread_id: str
    sender: str
    recipients: list[str]
    subject: str
    body: str
    received_at: datetime
    snippet: str = ""
    labels: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class UrgencyResult:
    label: str
    score: float
    reason: str


@dataclass(slots=True)
class ScheduleItem:
    email_id: str
    title: str
    start_at: str
    end_at: str | None
    participants: list[str]
    confidence: float
    source_excerpt: str


@dataclass(slots=True)
class ReplyDraft:
    email_id: str
    subject: str
    body: str
    tone: str
    rationale: str


@dataclass(slots=True)
class ProcessedEmail:
    message: MailMessage
    labels: list[str]
    urgency: UrgencyResult | None = None
    schedule_items: list[ScheduleItem] = field(default_factory=list)
    reply_draft: ReplyDraft | None = None
