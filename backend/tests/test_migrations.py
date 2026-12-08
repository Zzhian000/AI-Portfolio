from __future__ import annotations

from sqlalchemy import create_engine, inspect, text

from scripts.migrate import bootstrap_or_upgrade


def _columns(database_url: str, table: str) -> set[str]:
    engine = create_engine(database_url)
    try:
        return {
            column["name"]
            for column in inspect(engine).get_columns(table)
        }
    finally:
        engine.dispose()


def _revision(database_url: str) -> str:
    engine = create_engine(database_url)
    try:
        with engine.connect() as connection:
            return connection.execute(
                text("SELECT version_num FROM alembic_version")
            ).scalar_one()
    finally:
        engine.dispose()


def test_fresh_sqlite_migrates_to_head_without_duplicate_terms_columns(tmp_path):
    database_url = f"sqlite:///{(tmp_path / 'fresh.db').as_posix()}"

    assert bootstrap_or_upgrade(database_url) == "upgraded"
    assert _revision(database_url) == "0002_terms_consent"
    assert {"terms_version", "terms_accepted_at"} <= _columns(
        database_url, "users"
    )


def test_legacy_database_is_stamped_and_upgraded_to_head(tmp_path):
    database_url = f"sqlite:///{(tmp_path / 'legacy.db').as_posix()}"
    engine = create_engine(database_url)
    try:
        with engine.begin() as connection:
            connection.execute(
                text(
                    "CREATE TABLE users ("
                    "id VARCHAR(36) PRIMARY KEY, "
                    "email VARCHAR(320) NOT NULL UNIQUE"
                    ")"
                )
            )
    finally:
        engine.dispose()

    assert bootstrap_or_upgrade(database_url) == "stamped_existing_upgraded"
    assert _revision(database_url) == "0002_terms_consent"
    assert {"terms_version", "terms_accepted_at"} <= _columns(
        database_url, "users"
    )
