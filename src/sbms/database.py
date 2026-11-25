from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import sessionmaker

from sbms.config import Settings
from sbms.models import Base


def create_database(settings: Settings):
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    if settings.database_url.startswith("sqlite:///"):
        from pathlib import Path

        dbpath = settings.database_url.removeprefix("sqlite:///")
        if dbpath != ":memory:":
            Path(dbpath).parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(
        settings.database_url,
        connect_args={"check_same_thread": False, "timeout": 30}
        if settings.database_url.startswith("sqlite")
        else {},
        pool_pre_ping=True,
    )
    if engine.dialect.name == "sqlite":

        @event.listens_for(engine, "connect")
        def sqlite_options(connection, _):
            connection.execute("PRAGMA foreign_keys=ON")
            connection.execute("PRAGMA journal_mode=WAL")

    with engine.begin() as conn:
        if engine.dialect.name == "postgresql":
            conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        Base.metadata.create_all(conn)
        if engine.dialect.name == "postgresql":
            conn.execute(
                text(
                    "CREATE INDEX IF NOT EXISTS ix_revision_fts ON revisions "
                    "USING gin (to_tsvector('simple', search_text))"
                )
            )
        else:
            conn.execute(
                text(
                    "CREATE VIRTUAL TABLE IF NOT EXISTS skill_fts "
                    "USING fts5(revision_id UNINDEXED, search_text)"
                )
            )
    return engine, sessionmaker(engine, expire_on_commit=False)
