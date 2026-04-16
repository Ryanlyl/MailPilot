from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from mailpilot.providers.base import MailProvider
from mailpilot.schemas import MailMessage


class MockMailProvider(MailProvider):
    def __init__(self, sample_path: Path) -> None:
        self.sample_path = sample_path

    def fetch_messages(self, *, query: str, limit: int) -> list[MailMessage]:
        if not self.sample_path.exists():
            raise FileNotFoundError(f"Sample mail file not found: {self.sample_path}")

        records = json.loads(self.sample_path.read_text(encoding="utf-8"))
        messages = [self._to_mail_message(record) for record in records]
        filtered = self._apply_query(messages, query=query)
        return filtered[:limit]

    def _apply_query(self, messages: list[MailMessage], *, query: str) -> list[MailMessage]:
        if not query.strip():
            return messages
        lowered = query.lower()
        return [
            message
            for message in messages
            if lowered in message.subject.lower() or lowered in message.body.lower()
        ]

    def _to_mail_message(self, record: dict) -> MailMessage:
        return MailMessage(
            id=str(record["id"]),
            thread_id=str(record.get("thread_id", record["id"])),
            sender=record["sender"],
            recipients=record.get("recipients", []),
            subject=record["subject"],
            body=record["body"],
            received_at=datetime.fromisoformat(record["received_at"]),
            snippet=record.get("snippet", record["body"][:120]),
            labels=record.get("labels", []),
            metadata=record.get("metadata", {}),
        )
