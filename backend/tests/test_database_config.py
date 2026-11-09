"""Unit tests for P2-T01: database configuration (Settings.database_url).

No network access and no real PostgreSQL required — these only exercise URL assembly and the
existing Pydantic validation on the db_* fields (some already covered in test_config.py; the few
db_name/db_user cases not yet covered there are added here, scoped to this task).
"""

import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_database_url_uses_the_psycopg_driver():
    url = Settings(db_password="test-only-value").database_url
    assert url.startswith("postgresql+psycopg://")


def test_database_url_assembles_all_fields():
    settings = Settings(
        db_host="db.internal",
        db_port=6543,
        db_name="other",
        db_user="svc",
        db_password="test-only-value",
    )
    assert settings.database_url == "postgresql+psycopg://svc:test-only-value@db.internal:6543/other"


def test_database_url_with_default_settings_is_well_formed():
    # No password set (valid outside production — see test_config.py's production tests) — the URL
    # must still be a well-formed, parseable connection string rather than e.g. "user:@host..." twice.
    url = Settings().database_url
    assert url == "postgresql+psycopg://cybersentinel:@localhost:5432/cybersentinel"


@pytest.mark.parametrize(
    ("raw", "encoded"),
    [
        ("p@ss/word", "p%40ss%2Fword"),
        ("has space", "has+space"),
        ("has#hash&amp", "has%23hash%26amp"),
    ],
)
def test_database_url_percent_encodes_special_characters_in_password(raw, encoded):
    url = Settings(db_password=raw).database_url
    assert encoded in url
    assert raw not in url  # the raw, unencoded form must not appear (would corrupt the URL)


def test_database_url_percent_encodes_special_characters_in_user():
    url = Settings(db_user="svc@app").database_url
    assert "svc%40app" in url


@pytest.mark.parametrize("overrides", [{"db_name": ""}, {"db_user": ""}])
def test_invalid_database_identifiers_are_rejected(overrides):
    with pytest.raises(ValidationError):
        Settings(**overrides)
