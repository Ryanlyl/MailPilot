from __future__ import annotations

from abc import ABC, abstractmethod

from mailpilot.schemas import MailMessage


class BaseLabelClassifier(ABC):
    @abstractmethod
    def classify(self, message: MailMessage) -> list[str]:
        raise NotImplementedError


class RuleBasedLabelClassifier(BaseLabelClassifier):
    label_rules: dict[str, tuple[str, ...]] = {
        "action_required": (
            "please reply",
            "need your response",
            "approval",
            "confirm",
            "action required",
            "asap",
        ),
        "meeting": (
            "meeting",
            "calendar",
            "schedule",
            "zoom",
            "call",
            "agenda",
            "interview",
        ),
        "finance": (
            "invoice",
            "payment",
            "receipt",
            "reimbursement",
            "quote",
            "payroll",
        ),
        "support": (
            "issue",
            "bug",
            "error",
            "incident",
            "unable to",
            "support",
            "blocking",
        ),
        "newsletter": (
            "newsletter",
            "unsubscribe",
            "digest",
            "promotion",
            "weekly update",
        ),
    }

    def classify(self, message: MailMessage) -> list[str]:
        text = f"{message.subject}\n{message.body}".lower()
        labels = [
            label
            for label, keywords in self.label_rules.items()
            if any(keyword in text for keyword in keywords)
        ]
        return labels or ["general"]
