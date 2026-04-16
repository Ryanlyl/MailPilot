from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Iterable

from mailpilot.schemas import MailMessage, UrgencyResult


def _normalise_label(raw_label: str) -> str:
    label = raw_label.lower()
    if "high" in label or "urgent" in label or label.endswith("2"):
        return "high"
    if "medium" in label or "normal" in label or label.endswith("1"):
        return "medium"
    return "low"


class UrgencyAnalyzer(ABC):
    @abstractmethod
    def predict(self, message: MailMessage) -> UrgencyResult:
        raise NotImplementedError


class KeywordUrgencyAnalyzer(UrgencyAnalyzer):
    high_keywords = (
        "asap",
        "urgent",
        "immediately",
        "critical",
        "blocking",
        "today",
        "deadline",
        "outage",
    )
    medium_keywords = (
        "soon",
        "please review",
        "follow up",
        "tomorrow",
        "this week",
        "kind reminder",
        "confirm",
    )

    def predict(self, message: MailMessage) -> UrgencyResult:
        text = f"{message.subject}\n{message.body}".lower()
        matched_high = [kw for kw in self.high_keywords if kw in text]
        matched_medium = [kw for kw in self.medium_keywords if kw in text]

        if matched_high:
            score = min(0.65 + 0.08 * len(matched_high), 0.99)
            reason = f"Matched high urgency keywords: {', '.join(matched_high)}."
            return UrgencyResult(label="high", score=score, reason=reason)

        if matched_medium:
            score = min(0.45 + 0.07 * len(matched_medium), 0.85)
            reason = f"Matched medium urgency keywords: {', '.join(matched_medium)}."
            return UrgencyResult(label="medium", score=score, reason=reason)

        return UrgencyResult(
            label="low",
            score=0.18,
            reason="No strong urgency signal found in subject or body.",
        )


class TransformersUrgencyAnalyzer(UrgencyAnalyzer):
    def __init__(
        self,
        model_name: str,
        *,
        device: int = -1,
        label_map: dict[str, str] | None = None,
    ) -> None:
        self.model_name = model_name
        self.device = device
        self.label_map = {k.lower(): v for k, v in (label_map or {}).items()}
        self._classifier = None

    def _load_classifier(self):
        if self._classifier is None:
            try:
                from transformers import pipeline
            except ImportError as exc:
                raise RuntimeError(
                    "Transformers backend is not installed. Use `pip install -e .[ml]`."
                ) from exc

            self._classifier = pipeline(
                "text-classification",
                model=self.model_name,
                tokenizer=self.model_name,
                device=self.device,
            )
        return self._classifier

    def _map_label(self, raw_label: str) -> str:
        lowered = raw_label.lower()
        if lowered in self.label_map:
            return self.label_map[lowered]
        return _normalise_label(lowered)

    def predict(self, message: MailMessage) -> UrgencyResult:
        classifier = self._load_classifier()
        text = f"{message.subject}\n\n{message.body[:4000]}"
        result = classifier(text, truncation=True)[0]
        raw_label = str(result.get("label", "low"))
        return UrgencyResult(
            label=self._map_label(raw_label),
            score=float(result.get("score", 0.0)),
            reason=(
                f"Transformers model `{self.model_name}` predicted "
                f"`{raw_label}` for the email content."
            ),
        )


def summarise_labels(labels: Iterable[str]) -> str:
    values = list(labels)
    return ", ".join(values) if values else "general"
