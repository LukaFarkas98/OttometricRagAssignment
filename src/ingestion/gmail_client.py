from __future__ import annotations

import base64
import hashlib
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Any

from bs4 import BeautifulSoup
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from src.config import settings
from src.models import EmailRecord

SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]


def _decode_body(data: str | None) -> str:
    if not data:
        return ""
    padded = data + "=" * (-len(data) % 4)
    raw = base64.urlsafe_b64decode(padded.encode("utf-8"))
    text = raw.decode("utf-8", errors="ignore")
    if "<html" in text.lower():
        return BeautifulSoup(text, "html.parser").get_text(" ", strip=True)
    return text


class GmailClient:
    def __init__(self) -> None:
        self.service = self._build_service()

    def _build_service(self):
        creds = None
        if settings.gmail_token_file.exists():
            creds = Credentials.from_authorized_user_file(str(settings.gmail_token_file), SCOPES)
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                flow = InstalledAppFlow.from_client_secrets_file(str(settings.gmail_credentials_file), SCOPES)
                creds = flow.run_local_server(port=0)
            settings.gmail_token_file.write_text(creds.to_json(), encoding="utf-8")
        return build("gmail", "v1", credentials=creds)

    def fetch_messages(self, user_id: str, max_results: int = 25, query: str = "") -> list[EmailRecord]:
        api = self.service.users().messages()
        response = api.list(userId="me", maxResults=max_results, q=query or settings.gmail_query).execute()
        messages = response.get("messages", [])
        records: list[EmailRecord] = []

        for item in messages:
            raw_msg = api.get(userId="me", id=item["id"], format="full").execute()
            records.append(self._to_record(raw_msg, user_id))
        return records

    def _to_record(self, raw_msg: dict[str, Any], user_id: str) -> EmailRecord:
        payload = raw_msg.get("payload", {})
        headers = {h.get("name", "").lower(): h.get("value", "") for h in payload.get("headers", [])}
        parts = payload.get("parts", [])

        body = ""
        if payload.get("body", {}).get("data"):
            body = _decode_body(payload["body"]["data"])
        elif parts:
            for part in parts:
                mime = part.get("mimeType", "")
                if mime in {"text/plain", "text/html"}:
                    body = _decode_body(part.get("body", {}).get("data"))
                    if body:
                        break

        raw_date = headers.get("date")
        if raw_date:
            timestamp = parsedate_to_datetime(raw_date)
        else:
            ts_ms = int(raw_msg.get("internalDate", "0"))
            timestamp = datetime.fromtimestamp(ts_ms / 1000, tz=timezone.utc) if ts_ms else datetime.now(timezone.utc)

        raw_id = headers.get("message-id") or raw_msg.get("id", "")
        email_id = hashlib.sha256(raw_id.encode("utf-8", errors="ignore")).hexdigest()[:16]

        return EmailRecord(
            email_id=email_id,
            user_id=user_id,
            sender=headers.get("from", ""),
            recipient=headers.get("to", ""),
            subject=headers.get("subject", ""),
            body=body,
            timestamp=timestamp,
            source_link=f"https://mail.google.com/mail/u/0/#inbox/{raw_msg.get('id', '')}",
        )
