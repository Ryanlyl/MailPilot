from __future__ import annotations

from abc import ABC, abstractmethod

from mailpilot.schemas import MailMessage


class MailProvider(ABC):
    @abstractmethod
    def fetch_messages(self, *, query: str, limit: int) -> list[MailMessage]:
        raise NotImplementedError
