"""Lightweight startup migration: a no-framework local tool still needs to not
crash when a model gains a column. ensure_schema adds missing columns to existing
tables (nullable), so an older dev SQLite file keeps working."""
from sqlalchemy import create_engine, inspect, text

from app.db import ensure_schema


def test_ensure_schema_adds_missing_column():
    engine = create_engine("sqlite://")
    # simulate an OLD 'scan' table created before the `issues` column existed
    with engine.begin() as c:
        c.execute(text(
            "CREATE TABLE scan (id INTEGER PRIMARY KEY, resume_id INT, jd_id INT, "
            "title TEXT, match_rate FLOAT, subscores TEXT, term_alignment TEXT, "
            "created_at TEXT)"
        ))

    ensure_schema(engine)

    cols = {c["name"] for c in inspect(engine).get_columns("scan")}
    assert "issues" in cols


def test_ensure_schema_is_idempotent():
    engine = create_engine("sqlite://")
    with engine.begin() as c:
        c.execute(text("CREATE TABLE scan (id INTEGER PRIMARY KEY, issues TEXT)"))
    ensure_schema(engine)
    ensure_schema(engine)  # second run must not raise
    cols = {c["name"] for c in inspect(engine).get_columns("scan")}
    assert "issues" in cols
