"""Runnable server entry: `uvicorn app.api.server:app`.

Uses a file-backed SQLite DB next to the backend (gitignored). CORS is open to
localhost so the Vite frontend (M4) can call it during local development.
"""
from __future__ import annotations

from pathlib import Path

from fastapi.middleware.cors import CORSMiddleware
from sqlmodel import SQLModel, create_engine

from app.api.app import create_app
from app.db import ensure_schema

DB_PATH = Path(__file__).resolve().parents[2] / "data" / "ats.db"
DB_PATH.parent.mkdir(parents=True, exist_ok=True)

engine = create_engine(f"sqlite:///{DB_PATH}", connect_args={"check_same_thread": False})
SQLModel.metadata.create_all(engine)
ensure_schema(engine)  # add columns a pre-existing dev DB may be missing

app = create_app(engine)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)
