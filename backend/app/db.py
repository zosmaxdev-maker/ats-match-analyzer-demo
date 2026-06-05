"""Persistence models (spec §6). A scan references resume + JD snapshots and
stores extracted_terms / term_alignment as JSON so a historical scan renders
exactly as it did, regardless of later taxonomy changes."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import inspect, text
from sqlmodel import Field, SQLModel


def _now() -> datetime:
    return datetime.now(timezone.utc)


def ensure_schema(engine) -> None:
    """No-framework migration for this single-user local tool: add any model
    column missing from an existing table (nullable), so an older dev SQLite
    file doesn't crash after the schema grows. Idempotent."""
    insp = inspect(engine)
    for table in SQLModel.metadata.tables.values():
        if not insp.has_table(table.name):
            continue
        existing = {c["name"] for c in insp.get_columns(table.name)}
        for col in table.columns:
            if col.name not in existing:
                coltype = col.type.compile(engine.dialect)
                with engine.begin() as conn:
                    conn.execute(text(
                        f'ALTER TABLE "{table.name}" ADD COLUMN "{col.name}" {coltype}'
                    ))


class Resume(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    source_path: Optional[str] = None
    parsed_text: str
    sections: str = "{}"            # JSON blob
    created_at: datetime = Field(default_factory=_now)


class JobDescription(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    title: str = ""
    company: Optional[str] = None
    source_url: Optional[str] = None
    raw_text: str
    extracted_terms: str = "[]"     # JSON blob
    created_at: datetime = Field(default_factory=_now)


class Scan(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    resume_id: int = Field(foreign_key="resume.id")
    jd_id: int = Field(foreign_key="jobdescription.id")
    title: str = ""                 # denormalized JD title for history list
    match_rate: float = 0.0
    subscores: str = "{}"           # JSON blob
    term_alignment: str = "[]"      # JSON blob
    issues: str = "{}"              # JSON blob: diagnostic issues by category
    created_at: datetime = Field(default_factory=_now)
