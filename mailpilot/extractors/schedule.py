from __future__ import annotations

import re
from abc import ABC, abstractmethod
from datetime import datetime

from dateutil import parser

from mailpilot.schemas import MailMessage, ScheduleItem


class ScheduleExtractor(ABC):
    @abstractmethod
    def extract(self, message: MailMessage) -> list[ScheduleItem]:
        raise NotImplementedError


class RegexScheduleExtractor(ScheduleExtractor):
    time_hint_pattern = re.compile(
        r"(\d{4}-\d{1,2}-\d{1,2}|\d{1,2}[:：]\d{2}|am|pm|tomorrow|today|monday|tuesday|wednesday|thursday|friday|saturday|sunday)",
        re.IGNORECASE,
    )

    def extract(self, message: MailMessage) -> list[ScheduleItem]:
        candidates = self._candidate_lines(message.body)
        items = []
        for line in candidates:
            parsed = self._parse_datetime(line, reference=message.received_at)
            if parsed is None:
                continue
            items.append(
                ScheduleItem(
                    email_id=message.id,
                    title=self._infer_title(message.subject, line),
                    start_at=parsed.isoformat(),
                    end_at=None,
                    participants=[message.sender],
                    confidence=0.72,
                    source_excerpt=line,
                )
            )
        return items

    def _candidate_lines(self, body: str) -> list[str]:
        segments = re.split(r"[\n。!?！？]+", body)
        return [
            segment.strip()
            for segment in segments
            if segment.strip() and self.time_hint_pattern.search(segment)
        ]

    def _parse_datetime(
        self,
        text: str,
        *,
        reference: datetime,
    ) -> datetime | None:
        default = reference.replace(hour=9, minute=0, second=0, microsecond=0)
        try:
            return parser.parse(text, fuzzy=True, default=default)
        except (OverflowError, ValueError):
            return None

    def _infer_title(self, subject: str, excerpt: str) -> str:
        lowered = excerpt.lower()
        if "interview" in lowered:
            return "Interview"
        if "review" in lowered:
            return "Review meeting"
        if "call" in lowered or "zoom" in lowered:
            return "Call / Zoom meeting"
        return subject
