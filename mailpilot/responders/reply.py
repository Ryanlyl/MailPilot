from __future__ import annotations

from abc import ABC, abstractmethod

from mailpilot.schemas import MailMessage, ReplyDraft, ScheduleItem, UrgencyResult
from mailpilot.urgency import summarise_labels


class ReplyGenerator(ABC):
    @abstractmethod
    def generate(
        self,
        message: MailMessage,
        labels: list[str],
        urgency: UrgencyResult | None,
        schedule_items: list[ScheduleItem],
    ) -> ReplyDraft | None:
        raise NotImplementedError


class TemplateReplyGenerator(ReplyGenerator):
    ignored_labels = {"newsletter"}

    def generate(
        self,
        message: MailMessage,
        labels: list[str],
        urgency: UrgencyResult | None,
        schedule_items: list[ScheduleItem],
    ) -> ReplyDraft | None:
        if set(labels) == self.ignored_labels:
            return None

        priority_sentence = self._priority_sentence(urgency)
        schedule_sentence = self._schedule_sentence(schedule_items)
        label_summary = summarise_labels(labels)
        body = "\n".join(
            [
                "Hi,",
                "",
                "Thanks for your email.",
                priority_sentence,
                schedule_sentence,
                "I have reviewed the request and will continue with the next steps.",
                "",
                f"Context captured by MailPilot: {label_summary}.",
                "",
                "Best regards,",
                "MailPilot Agent",
            ]
        ).strip()
        rationale = (
            "Generated a template reply because the email is not a passive newsletter "
            "and may require acknowledgement or follow-up."
        )
        return ReplyDraft(
            email_id=message.id,
            subject=f"Re: {message.subject}",
            body=body,
            tone="professional",
            rationale=rationale,
        )

    def _priority_sentence(self, urgency: UrgencyResult | None) -> str:
        if urgency is None:
            return "I am reviewing the details and will follow up shortly."
        if urgency.label == "high":
            return "This looks time-sensitive, so I will prioritize it immediately."
        if urgency.label == "medium":
            return "I will review this promptly and get back to you soon."
        return "I have noted the request and will handle it in the normal queue."

    def _schedule_sentence(self, schedule_items: list[ScheduleItem]) -> str:
        if not schedule_items:
            return "No explicit calendar action is required from the extracted content."
        first_item = schedule_items[0]
        return (
            f"I also noted a schedule-related item around {first_item.start_at} "
            "and will align on that timeline."
        )
