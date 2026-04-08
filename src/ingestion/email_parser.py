import hashlib
from datetime import datetime
from email import policy
from email.parser import BytesParser
from email.utils import parsedate_to_datetime
from pathlib import Path

from bs4 import BeautifulSoup

from src.models import EmailRecord


def _payload_to_text(msg) -> str:
    if msg.is_multipart():
        parts = []
        for part in msg.walk():
            content_type = part.get_content_type()
            disposition = str(part.get("Content-Disposition", ""))
            if "attachment" in disposition:
                continue
            if content_type in {"text/plain", "text/html"}:
                charset = part.get_content_charset() or "utf-8"
                payload = part.get_payload(decode=True) or b""
                text = payload.decode(charset, errors="ignore")
                if content_type == "text/html":
                    text = BeautifulSoup(text, "html.parser").get_text(" ", strip=True)
                parts.append(text.strip())
        return "\n".join([p for p in parts if p])

    payload = msg.get_payload(decode=True) or b""
    charset = msg.get_content_charset() or "utf-8"
    text = payload.decode(charset, errors="ignore")
    if msg.get_content_type() == "text/html":
        text = BeautifulSoup(text, "html.parser").get_text(" ", strip=True)
    return text.strip()


def parse_eml(path: Path, user_id: str) -> EmailRecord:
    with path.open("rb") as fh:
        msg = BytesParser(policy=policy.default).parse(fh)

    sender = msg.get("From", "")
    recipient = msg.get("To", "")
    subject = msg.get("Subject", "")
    date_header = msg.get("Date")
    if date_header:
        timestamp = parsedate_to_datetime(date_header)
    else:
        timestamp = datetime.utcnow()

    body = _payload_to_text(msg)
    raw_id = msg.get("Message-ID") or f"{path.name}:{timestamp.isoformat()}:{subject}"
    email_id = hashlib.sha256(raw_id.encode("utf-8", errors="ignore")).hexdigest()[:16]

    return EmailRecord(
        email_id=email_id,
        user_id=user_id,
        sender=sender,
        recipient=recipient,
        subject=subject,
        body=body,
        timestamp=timestamp,
        source_link=f"local://{path.as_posix()}",
    )
