from __future__ import annotations

from dataclasses import dataclass

from mailpilot.classifiers.labeling import BaseLabelClassifier, RuleBasedLabelClassifier
from mailpilot.extractors.schedule import RegexScheduleExtractor, ScheduleExtractor
from mailpilot.providers.base import MailProvider
from mailpilot.providers.mock import MockMailProvider
from mailpilot.responders.reply import ReplyGenerator, TemplateReplyGenerator
from mailpilot.settings import AppConfig
from mailpilot.urgency import (
    KeywordUrgencyAnalyzer,
    TransformersUrgencyAnalyzer,
    UrgencyAnalyzer,
)


@dataclass(slots=True)
class AgentServices:
    mail_provider: MailProvider
    labeler: BaseLabelClassifier
    urgency_analyzer: UrgencyAnalyzer
    schedule_extractor: ScheduleExtractor
    reply_generator: ReplyGenerator


def build_provider(config: AppConfig, provider_name: str) -> MailProvider:
    if provider_name == "gmail":
        from mailpilot.providers.gmail import GmailMailProvider

        return GmailMailProvider(
            credentials_path=str(config.resolve_path(config.gmail_credentials_path)),
            token_path=str(config.resolve_path(config.gmail_token_path)),
        )

    return MockMailProvider(sample_path=config.resolve_path(config.sample_email_path))


def build_urgency_analyzer(
    config: AppConfig,
    urgency_backend: str,
    model_name: str,
) -> UrgencyAnalyzer:
    del config
    if urgency_backend == "transformers":
        return TransformersUrgencyAnalyzer(model_name=model_name)
    return KeywordUrgencyAnalyzer()


def build_services(
    config: AppConfig,
    *,
    provider_name: str | None = None,
    urgency_backend: str | None = None,
    model_name: str | None = None,
) -> AgentServices:
    selected_provider = provider_name or config.default_provider
    selected_backend = urgency_backend or config.urgency_backend
    selected_model_name = model_name or config.urgency_model_name

    return AgentServices(
        mail_provider=build_provider(config, selected_provider),
        labeler=RuleBasedLabelClassifier(),
        urgency_analyzer=build_urgency_analyzer(
            config,
            selected_backend,
            selected_model_name,
        ),
        schedule_extractor=RegexScheduleExtractor(),
        reply_generator=TemplateReplyGenerator(),
    )
