from __future__ import annotations

import base64
import re
from datetime import UTC, datetime
from pathlib import Path

from mailpilot.providers.base import MailProvider
from mailpilot.schemas import MailMessage


class GmailMailProvider(MailProvider):
    scopes = ["https://www.googleapis.com/auth/gmail.readonly"]

    def __init__(
        self,
        credentials_path: str,
        token_path: str,
        *,
        user_id: str = "me",
    ) -> None:
        self.credentials_path = Path(credentials_path)
        self.token_path = Path(token_path)
        self.user_id = user_id

    def fetch_messages(self, *, query: str, limit: int) -> list[MailMessage]:
        service = self._get_service()
        response = (
            service.users()
            .messages()
            .list(userId=self.user_id, q=query, maxResults=limit)
            .execute()
        )
        message_refs = response.get("messages", [])
        return [self._fetch_one(service, ref["id"]) for ref in message_refs]

    def _get_service(self):
        try:
            from google.auth.transport.requests import Request
            from google.oauth2.credentials import Credentials
            from google_auth_oauthlib.flow import InstalledAppFlow
            from googleapiclient.discovery import build
        except ImportError as exc:
            raise RuntimeError(
                "Gmail dependencies are missing. Use `pip install -e .[gmail]`."
            ) from exc

        credentials = None
        if self.token_path.exists():
            credentials = Credentials.from_authorized_user_file(
                str(self.token_path),
                self.scopes,
            )

        if not credentials or not credentials.valid:
            if credentials and credentials.expired and credentials.refresh_token:
                credentials.refresh(Request())
            else:
                flow = InstalledAppFlow.from_client_secrets_file(
                    str(self.credentials_path),
                    self.scopes,
                )
                credentials = flow.run_local_server(port=0)

            self.token_path.parent.mkdir(parents=True, exist_ok=True)
            self.token_path.write_text(credentials.to_json(), encoding="utf-8")

        return build("gmail", "v1", credentials=credentials)

    def _fetch_one(self, service, message_id: str) -> MailMessage:
        payload = (
            service.users()
            .messages()
            .get(userId=self.user_id, id=message_id, format="full")
            .execute()
        )
        headers = self._headers_to_dict(payload.get("payload", {}).get("headers", []))
        subject = headers.get("subject", "(no subject)")
        sender = headers.get("from", "unknown")
        recipients = [
            value.strip()
            for value in headers.get("to", "").split(",")
            if value.strip()
        ]
        body = self._extract_body(payload.get("payload", {}))
        internal_date = payload.get("internalDate")
        received_at = datetime.now(tz=UTC)
        if internal_date:
            received_at = datetime.fromtimestamp(int(internal_date) / 1000, tz=UTC)

        return MailMessage(
            id=payload["id"],
            thread_id=payload.get("threadId", payload["id"]),
            sender=sender,
            recipients=recipients,
            subject=subject,
            body=body,
            received_at=received_at,
            snippet=payload.get("snippet", ""),
            labels=payload.get("labelIds", []),
            metadata={"headers": headers},
        )

    def _headers_to_dict(self, headers: list[dict]) -> dict[str, str]:
        return {
            str(header.get("name", "")).lower(): str(header.get("value", ""))
            for header in headers
        }

    def _extract_body(self, payload: dict) -> str:
        mime_type = payload.get("mimeType", "")
        body = payload.get("body", {})
        data = body.get("data")
        if data and mime_type in {"text/plain", "text/html"}:
            decoded = base64.urlsafe_b64decode(data.encode("utf-8")).decode(
                "utf-8",
                errors="ignore",
            )
            if mime_type == "text/html":
                return re.sub(r"<[^>]+>", " ", decoded)
            return decoded

        for part in payload.get("parts", []):
            extracted = self._extract_body(part)
            if extracted.strip():
                return extracted
        return ""
