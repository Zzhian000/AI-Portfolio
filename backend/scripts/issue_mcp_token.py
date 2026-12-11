from __future__ import annotations

import argparse
import os
import secrets

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app import models


def issue_mcp_configuration(db: Session, email: str) -> tuple[str, str]:
    normalized_email = email.strip().lower()
    user = db.scalar(select(models.User).where(models.User.email == normalized_email))
    if not user:
        raise ValueError("未找到该邮箱对应的用户。")
    workspace = db.scalar(
        select(models.Workspace)
        .where(
            models.Workspace.owner_user_id == user.id,
            models.Workspace.status == "active",
            models.Workspace.deleted_at.is_(None),
        )
        .order_by(models.Workspace.created_at)
    )
    if not workspace:
        raise ValueError("该用户没有可用的工作区。")
    return secrets.token_urlsafe(48), workspace.id


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate a scoped MCP token and workspace binding without storing either value."
    )
    parser.add_argument("--email", required=True, help="Owner account email")
    parser.add_argument(
        "--database-url",
        default=os.getenv("DATABASE_URL", "sqlite:///./runtime/career_agent.db"),
        help="SQLAlchemy database URL (defaults to DATABASE_URL)",
    )
    args = parser.parse_args()

    engine = create_engine(args.database_url)
    with Session(engine) as db:
        token, workspace_id = issue_mcp_configuration(db, args.email)
    print(f"MCP_SCOPE_TOKEN={token}")
    print(f"MCP_WORKSPACE_ID={workspace_id}")


if __name__ == "__main__":
    main()
