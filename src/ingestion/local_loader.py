from pathlib import Path

from src.config import settings
from src.ingestion.attachments import extract_attachment_text
from src.ingestion.email_parser import parse_eml
from src.models import EmailRecord


def load_local_emails(user_id: str, folder_path: str | None = None) -> list[EmailRecord]:
    root = Path(folder_path) if folder_path else settings.sample_email_dir / user_id
    if not root.exists():
        return []

    emails: list[EmailRecord] = []
    for eml_path in sorted(root.rglob("*.eml")):
        record = parse_eml(eml_path, user_id=user_id)
        attachment_dir = eml_path.with_suffix("")
        if attachment_dir.exists() and attachment_dir.is_dir():
            chunks = [extract_attachment_text(fp) for fp in attachment_dir.iterdir() if fp.is_file()]
            record.attachments_text = "\n".join([c for c in chunks if c.strip()])
        emails.append(record)

    return emails
