from __future__ import annotations

# ruff: noqa: E402

import argparse
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import or_, select

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app import models
from app.db import create_engine_and_factory
from app.workspace_data import purge_workspace_contents

load_dotenv(BACKEND_ROOT.parent / ".env", override=False)


def test_user_filter():
    return or_(
        models.User.email.like("e2e-%@example.com"),
        models.User.email.like("phone-199%@login.local"),
        models.User.email == "phone-13800138000@login.local",
        models.User.email == "phone-13900139000@login.local",
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Remove known local E2E accounts and their workspace data."
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Actually delete. Without this flag, only prints matching accounts.",
    )
    args = parser.parse_args()
    app_env = os.getenv("APP_ENV", "development").strip().lower()
    if args.apply and app_env not in {"development", "test"}:
        print(f"refused=true app_env={app_env!r}", file=sys.stderr)
        raise SystemExit(2)

    database_url = os.getenv(
        "DATABASE_URL", "sqlite:///./runtime/career-agent.db"
    )
    if database_url.startswith("sqlite:///./"):
        relative = database_url.removeprefix("sqlite:///./")
        database_url = f"sqlite:///{(BACKEND_ROOT.parent / relative).as_posix()}"
    engine, factory = create_engine_and_factory(database_url)
    with factory() as db:
        users = list(db.scalars(select(models.User).where(test_user_filter())))
        print(f"matched_accounts={len(users)}")
        for user in users:
            print(f"account={user.email} user_id={user.id}")
        if not args.apply:
            print("dry_run=true")
            return

        for user in users:
            workspaces = list(
                db.scalars(
                    select(models.Workspace).where(
                        models.Workspace.owner_user_id == user.id
                    )
                )
            )
            for workspace in workspaces:
                purge_workspace_contents(db, workspace.id)
                db.query(models.SessionToken).filter(
                    models.SessionToken.workspace_id == workspace.id
                ).delete(synchronize_session=False)
                db.delete(workspace)
                db.flush()
            db.query(models.SessionToken).filter(
                models.SessionToken.user_id == user.id
            ).delete(synchronize_session=False)
            db.query(models.AuthCode).filter(
                models.AuthCode.email == user.email
            ).delete(synchronize_session=False)
            db.delete(user)
            db.flush()
        db.commit()
        print(f"deleted_accounts={len(users)}")

    engine.dispose()


if __name__ == "__main__":
    main()
