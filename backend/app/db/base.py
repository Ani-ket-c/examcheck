"""Database base classes, mixins, and engine setup.

Design informed by GradeMate app/db/base.py:
  - UUID primary keys (Python uuid4 for SQLite compat)
  - Timestamp mixin with created_at / updated_at
  - Naming convention for constraints
"""

import uuid
from datetime import datetime, timezone

from sqlalchemy import String, DateTime, create_engine, event, inspect
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    mapped_column,
    sessionmaker,
    Session,
)
from app.config import get_settings

# ---------------------------------------------------------------------------
# Base & Mixins
# ---------------------------------------------------------------------------

class Base(DeclarativeBase):
    pass


class UUIDMixin:
    """UUID primary key generated in Python (SQLite-safe)."""
    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )


class TimestampMixin:
    """Audit timestamps."""
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )


# ---------------------------------------------------------------------------
# Engine & Session
# ---------------------------------------------------------------------------

_engine = None
_SessionLocal = None


def _get_engine():
    global _engine
    if _engine is None:
        settings = get_settings()
        connect_args = {}
        if settings.database_url.startswith("sqlite"):
            connect_args["check_same_thread"] = False
        _engine = create_engine(
            settings.database_url,
            connect_args=connect_args,
            echo=settings.debug,
        )
        # Enable WAL mode and foreign keys for SQLite
        if settings.database_url.startswith("sqlite"):
            @event.listens_for(_engine, "connect")
            def _set_sqlite_pragma(dbapi_conn, connection_record):
                cursor = dbapi_conn.cursor()
                cursor.execute("PRAGMA journal_mode=WAL")
                cursor.execute("PRAGMA foreign_keys=ON")
                cursor.close()
    return _engine


def get_session_factory() -> sessionmaker:
    global _SessionLocal
    if _SessionLocal is None:
        _SessionLocal = sessionmaker(bind=_get_engine(), expire_on_commit=False)
    return _SessionLocal


def get_db():
    """FastAPI dependency — yields a DB session."""
    factory = get_session_factory()
    db: Session = factory()
    try:
        yield db
    finally:
        db.close()


def create_tables():
    """Create all tables. Used in dev; production uses Alembic."""
    engine = _get_engine()
    Base.metadata.create_all(bind=engine)
    # Small forward-only dev migration for databases created before publication gating.
    if "exams" in inspect(engine).get_table_names():
        exam_columns = {column["name"] for column in inspect(engine).get_columns("exams")}
        with engine.begin() as connection:
            if "results_published" not in exam_columns:
                connection.exec_driver_sql("ALTER TABLE exams ADD COLUMN results_published BOOLEAN NOT NULL DEFAULT 0")
            if "revaluation_deadline" not in exam_columns:
                connection.exec_driver_sql("ALTER TABLE exams ADD COLUMN revaluation_deadline DATETIME")
    if "booklets" in inspect(engine).get_table_names():
        booklet_columns = {column["name"] for column in inspect(engine).get_columns("booklets")}
        if "processing_error" not in booklet_columns:
            with engine.begin() as connection:
                connection.exec_driver_sql("ALTER TABLE booklets ADD COLUMN processing_error TEXT")
    if "question_paper_drafts" in inspect(engine).get_table_names():
        draft_columns = {column["name"] for column in inspect(engine).get_columns("question_paper_drafts")}
        with engine.begin() as connection:
            if "extracted_text" not in draft_columns:
                connection.exec_driver_sql("ALTER TABLE question_paper_drafts ADD COLUMN extracted_text TEXT NOT NULL DEFAULT ''")
            if "status" not in draft_columns:
                connection.exec_driver_sql("ALTER TABLE question_paper_drafts ADD COLUMN status VARCHAR(20) NOT NULL DEFAULT 'ready'")
            if "processing_error" not in draft_columns:
                connection.exec_driver_sql("ALTER TABLE question_paper_drafts ADD COLUMN processing_error TEXT")
