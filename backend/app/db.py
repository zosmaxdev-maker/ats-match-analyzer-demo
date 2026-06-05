"""Persistence models (spec §6). A scan references resume + JD snapshots and
stores extracted_terms / term_alignment as JSON so a historical scan renders
exactly as it did, regardless of later taxonomy changes."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from sqlmodel import Field, SQLModel


def _now() -> datetime:
    return datetime.now(timezone.utc)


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
    created_at: datetime = Field(default_factory=_now)
