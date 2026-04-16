from __future__ import annotations

from dataclasses import dataclass
from os import getenv
from pathlib import Path


@dataclass(slots=True)
class AppConfig:
    default_provider: str = "mock"
    sample_email_path: str = "data/sample_emails.json"
    gmail_query: str = "newer_than:7d"
    default_limit: int = 10
    urgency_backend: str = "keyword"
    urgency_model_name: str = "bert-base-uncased"
    gmail_credentials_path: str = "secrets/gmail_client_secret.json"
    gmail_token_path: str = "secrets/gmail_token.json"

    @classmethod
    def from_env(cls) -> "AppConfig":
        return cls(
            default_provider=getenv("MAILPILOT_PROVIDER", "mock"),
            sample_email_path=getenv(
                "MAILPILOT_SAMPLE_EMAIL_PATH",
                "data/sample_emails.json",
            ),
            gmail_query=getenv("MAILPILOT_GMAIL_QUERY", "newer_than:7d"),
            default_limit=int(getenv("MAILPILOT_DEFAULT_LIMIT", "10")),
            urgency_backend=getenv("MAILPILOT_URGENCY_BACKEND", "keyword"),
            urgency_model_name=getenv(
                "MAILPILOT_URGENCY_MODEL_NAME",
                "bert-base-uncased",
            ),
            gmail_credentials_path=getenv(
                "MAILPILOT_GMAIL_CREDENTIALS",
                "secrets/gmail_client_secret.json",
            ),
            gmail_token_path=getenv(
                "MAILPILOT_GMAIL_TOKEN",
                "secrets/gmail_token.json",
            ),
        )

    def resolve_path(self, value: str) -> Path:
        path = Path(value)
        return path if path.is_absolute() else Path.cwd() / path
