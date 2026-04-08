from pathlib import Path

from pypdf import PdfReader


def extract_attachment_text(path: Path) -> str:
    if not path.exists() or not path.is_file():
        return ""

    suffix = path.suffix.lower()
    if suffix in {".txt", ".md", ".csv"}:
        return path.read_text(encoding="utf-8", errors="ignore")

    if suffix == ".pdf":
        try:
            reader = PdfReader(str(path))
            return "\n".join(page.extract_text() or "" for page in reader.pages)
        except Exception:
            return ""

    return ""
