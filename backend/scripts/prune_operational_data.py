from __future__ import annotations

# ruff: noqa: E402

import os
import sys
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app import models
from app.db import create_engine_and_factory
from app.security import utcnow

load_dotenv(BACKEND_ROOT.parent / ".env", override=False)


def main() -> None:
    database_url = os.getenv(
        "DATABASE_URL", "sqlite:///./runtime/career-agent.db"
    )
    if database_url.startswith("sqlite:///./"):
        relative = database_url.removeprefix("sqlite:///./")
        database_url = f"sqlite:///{(BACKEND_ROOT.parent / relative).as_posix()}"

    analytics_days = max(30, int(os.getenv("ANALYTICS_RETENTION_DAYS", "180")))
    revoked_days = max(1, int(os.getenv("REVOKED_SESSION_RETENTION_DAYS", "30")))
    auth_code_days = max(1, int(os.getenv("AUTH_CODE_RETENTION_DAYS", "2")))
    now = utcnow()

    engine, factory = create_engine_and_factory(database_url)
    deleted = {
        "analytics_events": 0,
        "sessions": 0,
        "auth_codes": 0,
    }
    with factory() as db:
        deleted["analytics_events"] = (
            db.query(models.AnalyticsEvent)
            .filter(
                models.AnalyticsEvent.occurred_at
                < now - timedelta(days=analytics_days)
            )
            .delete(synchronize_session=False)
        )
        deleted["sessions"] = (
            db.query(models.SessionToken)
            .filter(
                models.SessionToken.revoked_at.is_not(None),
                models.SessionToken.revoked_at
                < now - timedelta(days=revoked_days),
            )
            .delete(synchronize_session=False)
        )
        deleted["auth_codes"] = (
            db.query(models.AuthCode)
            .filter(
                models.AuthCode.expires_at
                < now - timedelta(days=auth_code_days)
            )
            .delete(synchronize_session=False)
        )
        db.commit()

    engine.dispose()
    print(" ".join(f"{key}={value}" for key, value in deleted.items()))


if __name__ == "__main__":
    main()
