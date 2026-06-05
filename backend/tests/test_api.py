"""M3 API + persistence (spec §8). Smoke-tested through FastAPI TestClient
against an in-memory SQLite, exercising the full resume->jd->scan->history loop."""
import io

import pytest
from docx import Document
from fastapi.testclient import TestClient
from sqlmodel import SQLModel, create_engine
from sqlmodel.pool import StaticPool

from app.api.app import create_app


@pytest.fixture
def client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    app = create_app(engine)
    return TestClient(app)


def _docx_bytes():
    doc = Document()
    for ln in ["Zetian Zheng", "SKILLS", "Python, Kafka, Kubernetes",
               "EXPERIENCE", "Built data pipelines with Kafka."]:
        doc.add_paragraph(ln)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def test_post_jd_paste_returns_terms(client):
    r = client.post("/api/jd", json={
        "text": "Need Python, Kafka, Airflow and communication.",
        "title": "Senior SWE",
    })
    assert r.status_code == 200
    body = r.json()
    assert "jd_id" in body
    assert body["title"] == "Senior SWE"
    terms = {t["term"] for t in body["extracted_terms"]}
    assert {"python", "kafka", "airflow", "communication"} <= terms


def test_post_resume_upload_returns_sections(client):
    r = client.post("/api/resume", files={
        "file": ("resume.docx", _docx_bytes(),
                 "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
    })
    assert r.status_code == 200
    body = r.json()
    assert "resume_id" in body
    assert "Kubernetes" in body["sections"]["SKILLS"]


def test_scan_resume_against_jd(client):
    jd_id = client.post("/api/jd", json={
        "text": "Need Python, Kafka, Kubernetes, Airflow.", "title": "JD",
    }).json()["jd_id"]
    resume_id = client.post("/api/resume", files={
        "file": ("r.docx", _docx_bytes(), "application/octet-stream"),
    }).json()["resume_id"]

    r = client.post("/api/scan", json={"resume_id": resume_id, "jd_id": jd_id})
    assert r.status_code == 200
    body = r.json()
    assert 0 < body["match_rate"] <= 100
    assert "hard_skills" in body["subscores"]
    missing = {t["term"] for t in body["term_alignment"] if not t["matched"]}
    assert "airflow" in missing  # in JD, not in résumé


def test_history_and_reload(client):
    jd_id = client.post("/api/jd", json={"text": "Python and Kafka.", "title": "T"}).json()["jd_id"]
    resume_id = client.post("/api/resume", files={
        "file": ("r.docx", _docx_bytes(), "application/octet-stream"),
    }).json()["resume_id"]
    scan_id = client.post("/api/scan", json={"resume_id": resume_id, "jd_id": jd_id}).json()["scan_id"]

    hist = client.get("/api/history").json()
    assert any(h["scan_id"] == scan_id for h in hist)

    reloaded = client.get(f"/api/scan/{scan_id}").json()
    assert reloaded["scan_id"] == scan_id
    assert "match_rate" in reloaded
    # history reload must be faithful: sub-scores + diagnostic issues persisted
    assert "subscores" in reloaded and "issues" in reloaded
    assert set(reloaded["issues"]) == {"searchability", "formatting", "recruiter_tips"}


def test_scan_includes_diagnostic_subscores_and_issues(client):
    jd_id = client.post("/api/jd", json={
        "text": "Senior Engineer role. Python and Kafka.", "title": "Senior Engineer",
    }).json()["jd_id"]
    resume_id = client.post("/api/resume", files={
        "file": ("r.docx", _docx_bytes(), "application/octet-stream"),
    }).json()["resume_id"]
    body = client.post("/api/scan", json={"resume_id": resume_id, "jd_id": jd_id}).json()

    # all five sub-scores present (spec §7)
    assert {"hard_skills", "soft_skills", "searchability", "formatting",
            "recruiter_tips"} <= set(body["subscores"])
    # issues grouped per diagnostic category, each a list
    assert set(body["issues"]) == {"searchability", "formatting", "recruiter_tips"}
    assert all(isinstance(v, list) for v in body["issues"].values())


def test_suggest_returns_honest_scaffolds(client):
    jd_id = client.post("/api/jd", json={
        "text": "Need Python, Kafka, Airflow.", "title": "SWE",
    }).json()["jd_id"]
    resume_id = client.post("/api/resume", files={
        "file": ("r.docx", _docx_bytes(), "application/octet-stream"),
    }).json()["resume_id"]
    scan_id = client.post("/api/scan", json={"resume_id": resume_id, "jd_id": jd_id}).json()["scan_id"]

    r = client.post("/api/suggest", json={"scan_id": scan_id, "term": "airflow"})
    assert r.status_code == 200
    body = r.json()
    assert len(body["suggestions"]) >= 2
    # anti-fabrication: each suggestion is a fill-in scaffold
    assert all("[" in s for s in body["suggestions"])
    assert body["auto_applied"] is False


def test_suggest_unknown_scan_404(client):
    r = client.post("/api/suggest", json={"scan_id": 999, "term": "airflow"})
    assert r.status_code == 404


def test_scan_missing_ids_404(client):
    r = client.post("/api/scan", json={"resume_id": 999, "jd_id": 999})
    assert r.status_code == 404
