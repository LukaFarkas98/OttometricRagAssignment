from __future__ import annotations

import base64
import csv
import hashlib
import io
import re
from datetime import datetime, timezone
from typing import Any

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload
from pypdf import PdfReader

from src.config import settings
from src.models import EmailRecord

SCOPES = ["https://www.googleapis.com/auth/drive.readonly"]

FOLDER_PATTERNS = [
    re.compile(r"drive\.google\.com/drive/(?:u/\d+/)?folders/([a-zA-Z0-9_-]+)"),
    re.compile(r"[?&]id=([a-zA-Z0-9_-]+)"),
]


def resolve_folder_id(folder_id_or_url: str | None) -> str | None:
    if not folder_id_or_url:
        return None
    value = folder_id_or_url.strip()
    if "drive.google.com" not in value:
        return value
    for pattern in FOLDER_PATTERNS:
        match = pattern.search(value)
        if match:
            return match.group(1)
    return None


def _decode_google_doc_bytes(raw: bytes) -> str:
    try:
        return raw.decode("utf-8", errors="ignore")
    except Exception:
        return ""


def _decode_pdf_bytes(raw: bytes) -> str:
    try:
        reader = PdfReader(io.BytesIO(raw))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    except Exception:
        return ""


def _decode_csv_bytes(raw: bytes) -> str:
    text = raw.decode("utf-8", errors="ignore")
    reader = csv.reader(io.StringIO(text))
    return "\n".join(" | ".join(cell.strip() for cell in row if cell is not None) for row in reader)


class DriveClient:
    def __init__(self) -> None:
        self.service = self._build_service()

    def _build_service(self):
        creds = None
        if settings.drive_token_file.exists():
            creds = Credentials.from_authorized_user_file(str(settings.drive_token_file), SCOPES)
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                flow = InstalledAppFlow.from_client_secrets_file(
                    str(settings.gmail_credentials_file), SCOPES
                )
                creds = flow.run_local_server(port=0)
            settings.drive_token_file.write_text(creds.to_json(), encoding="utf-8")
        return build("drive", "v3", credentials=creds)

    def _download_file(self, file_id: str) -> bytes:
        request = self.service.files().get_media(fileId=file_id)
        buffer = io.BytesIO()
        downloader = MediaIoBaseDownload(buffer, request)
        done = False
        while not done:
            _, done = downloader.next_chunk()
        return buffer.getvalue()

    def _export_google_file(self, file_id: str, mime_type: str) -> bytes:
        request = self.service.files().export_media(fileId=file_id, mimeType=mime_type)
        buffer = io.BytesIO()
        downloader = MediaIoBaseDownload(buffer, request)
        done = False
        while not done:
            _, done = downloader.next_chunk()
        return buffer.getvalue()

    def _file_to_text(self, file_meta: dict[str, Any]) -> str:
        file_id = file_meta["id"]
        mime = file_meta.get("mimeType", "")

        # Folders are returned by Drive listing but are not directly ingestible as text.
        if mime == "application/vnd.google-apps.folder":
            return ""
        if mime == "application/vnd.google-apps.document":
            return _decode_google_doc_bytes(self._export_google_file(file_id, "text/plain"))
        if mime == "application/vnd.google-apps.spreadsheet":
            return _decode_csv_bytes(self._export_google_file(file_id, "text/csv"))
        if mime == "application/vnd.google-apps.presentation":
            return _decode_pdf_bytes(self._export_google_file(file_id, "application/pdf"))
        # Unsupported Google-native docs (Forms, Drawings, etc.) are skipped safely.
        if mime.startswith("application/vnd.google-apps."):
            return ""

        raw = self._download_file(file_id)
        if mime == "application/pdf":
            return _decode_pdf_bytes(raw)
        if mime in {
            "text/plain",
            "text/csv",
            "text/markdown",
            "application/json",
            "application/xml",
            "text/html",
        }:
            return _decode_google_doc_bytes(raw)

        return ""

    def fetch_files(
        self,
        user_id: str,
        folder_id_or_url: str | None = None,
        max_results: int = 100,
    ) -> list[EmailRecord]:
        folder_id = resolve_folder_id(folder_id_or_url)
        query_parts = [settings.drive_query]
        if folder_id:
            query_parts.append(f"'{folder_id}' in parents")
        query = " and ".join(part for part in query_parts if part.strip())

        fields = "nextPageToken, files(id,name,mimeType,modifiedTime,webViewLink)"
        page_token: str | None = None
        files: list[dict[str, Any]] = []

        while len(files) < max_results:
            response = (
                self.service.files()
                .list(
                    q=query,
                    pageSize=min(100, max_results - len(files)),
                    fields=fields,
                    pageToken=page_token,
                    includeItemsFromAllDrives=True,
                    supportsAllDrives=True,
                )
                .execute()
            )
            batch = response.get("files", [])
            files.extend(batch)
            page_token = response.get("nextPageToken")
            if not page_token or not batch:
                break

        out: list[EmailRecord] = []
        for file_meta in files:
            try:
                text = self._file_to_text(file_meta).strip()
            except Exception:
                # Keep ingestion resilient: skip problematic files and continue.
                continue
            if not text:
                continue

            modified = file_meta.get("modifiedTime")
            if modified:
                timestamp = datetime.fromisoformat(modified.replace("Z", "+00:00"))
            else:
                timestamp = datetime.now(timezone.utc)

            file_id = file_meta.get("id", "")
            name = file_meta.get("name", "drive_file")
            fallback_ref = f"{file_id}:{name}:{timestamp.isoformat()}"
            stable_id = file_id or base64.urlsafe_b64encode(
                fallback_ref.encode("utf-8", errors="ignore")
            ).decode("utf-8")
            email_id = hashlib.sha256(
                stable_id.encode("utf-8", errors="ignore")
            ).hexdigest()[:16]

            out.append(
                EmailRecord(
                    email_id=email_id,
                    user_id=user_id,
                    sender="google_drive",
                    recipient=user_id,
                    subject=f"Drive: {name}",
                    body=text,
                    timestamp=timestamp,
                    source_link=file_meta.get("webViewLink") or f"https://drive.google.com/file/d/{file_id}/view",
                )
            )

        return out
