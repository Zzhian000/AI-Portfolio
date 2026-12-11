from __future__ import annotations

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app import models
from app.db import Base
from scripts.issue_mcp_token import issue_mcp_configuration


def test_issue_mcp_configuration_binds_owner_workspace(tmp_path):
    engine = create_engine(f"sqlite:///{(tmp_path / 'mcp-token.db').as_posix()}")
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        user = models.User(email="owner@example.com")
        db.add(user)
        db.flush()
        workspace = models.Workspace(owner_user_id=user.id)
        db.add(workspace)
        db.commit()

        token, workspace_id = issue_mcp_configuration(db, "OWNER@example.com")

    assert len(token) >= 32
    assert workspace_id == workspace.id
