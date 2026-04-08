from pathlib import Path

from src.ingestion.email_parser import parse_eml


def test_parse_eml_extracts_core_fields():
    path = Path("data/sample_emails/user_alice/budget_update.eml")
    record = parse_eml(path, user_id="user_alice")
    assert record.user_id == "user_alice"
    assert record.subject == "Q4 budget update"
    assert "reduce paid ads" in record.body
    assert record.sender
    assert record.recipient
