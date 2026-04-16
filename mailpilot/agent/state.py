from __future__ import annotations

from operator import add
from typing import Annotated, Any, TypedDict

from mailpilot.schemas import MailMessage, ProcessedEmail, ReplyDraft, ScheduleItem


class AgentState(TypedDict, total=False):
    query: str
    limit: int
    emails: list[MailMessage]
    processed_emails: list[ProcessedEmail]
    schedule_items: list[ScheduleItem]
    reply_drafts: list[ReplyDraft]
    summary: dict[str, Any]
    activity_log: Annotated[list[str], add]
