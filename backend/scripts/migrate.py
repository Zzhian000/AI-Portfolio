from __future__ import annotations

# The script must add backend/ to sys.path before importing the app package.
# ruff: noqa: E402

import os
import sys
from pathlib import Path

from alembic import command
from alembic.config import Config
from dotenv import load_dotenv
from sqlalchemy import inspect

BACKEND_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = BACKEND_ROOT.parent
load_dotenv(PROJECT_ROOT / ".env", override=False)
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app import models  # noqa: F401
from app.db import Base, create_engine_and_factory


ALEMBIC_CONFIG = BACKEND_ROOT / "alembic.ini"
BASELINE_REVISION = "0001_baseline"


def bootstrap_or_upgrade(database_url: str | None = None) -> str:
    url = database_url or os.getenv(
        "DATABASE_URL", "sqlite:///./runtime/career_agent.db"
    )
    if url.startswith("sqlite:///./"):
        relative = url.removeprefix("sqlite:///./")
        url = f"sqlite:///{(PROJECT_ROOT / relative).as_posix()}"
    config = Config(str(ALEMBIC_CONFIG))
    config.set_main_option("sqlalchemy.url", url)
    config.attributes["database_url"] = url
    engine, _ = create_engine_and_factory(url)
    tables = set(inspect(engine).get_table_names())
    if tables and "alembic_version" not in tables:
        # Existing installs predate Alembic. Create only missing current tables,
        # mark the pre-Alembic schema as baseline, then apply forward migrations.
        Base.metadata.create_all(bind=engine)
        command.stamp(config, BASELINE_REVISION)
        command.upgrade(config, "head")
        result = "stamped_existing_upgraded"
    else:
        command.upgrade(config, "head")
        result = "upgraded"
    engine.dispose()
    return result


def main() -> None:
    print(bootstrap_or_upgrade())


if __name__ == "__main__":
    main()
