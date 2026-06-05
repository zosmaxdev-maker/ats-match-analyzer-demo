"""FastAPI app (spec §8). create_app(engine) wires the resume->jd->scan->history
REST surface over a SQLModel engine (injectable for tests)."""
from __future__ import annotations

import json
import tempfile
from dataclasses import asdict
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, UploadFile
from pydantic import BaseModel
from sqlmodel import Session, select

from app.db import JobDescription, Resume, Scan
from app.ingestion.jd import fetch_jd
from app.ingestion.resume import parse_resume
from app.scoring.diagnostics import diagnose
from app.scoring.extract import extract_terms
from app.scoring.scorer import score
from app.scoring.suggest import suggest_phrasings
from app.scoring.taxonomy import default_taxonomy

TAXO = default_taxonomy()


class JDIn(BaseModel):
    text: str | None = None
    url: str | None = None
    title: str | None = None


class ScanIn(BaseModel):
    resume_id: int
    jd_id: int


class SuggestIn(BaseModel):
    scan_id: int
    term: str


def _extracted_terms(text: str) -> list[dict]:
    counts = extract_terms(text, TAXO)
    return [
        {"term": t, "type": TAXO.type_of(t), "jd_count": c}
        for t, c in sorted(counts.items(), key=lambda kv: kv[1], reverse=True)
    ]


def create_app(engine) -> FastAPI:
    app = FastAPI(title="ATS Match Analyzer")

    def get_session():
        with Session(engine) as session:
            yield session

    @app.post("/api/jd")
    def ingest_jd(body: JDIn, session: Session = Depends(get_session)):
        if body.url:
            parsed = fetch_jd(body.url)
            title, company, text, url = parsed.title, parsed.company, parsed.text, body.url
        elif body.text is not None:
            title, company, text, url = (body.title or "Pasted JD"), None, body.text, None
        else:
            raise HTTPException(400, "provide `text` or `url`")
        terms = _extracted_terms(text)
        jd = JobDescription(title=title, company=company, source_url=url,
                            raw_text=text, extracted_terms=json.dumps(terms))
        session.add(jd)
        session.commit()
        session.refresh(jd)
        return {"jd_id": jd.id, "title": jd.title, "company": jd.company,
                "extracted_terms": terms}

    @app.post("/api/resume")
    async def ingest_resume(file: UploadFile, session: Session = Depends(get_session)):
        suffix = Path(file.filename or "").suffix.lower() or ".docx"
        data = await file.read()
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=True) as tmp:
            tmp.write(data)
            tmp.flush()
            parsed = parse_resume(tmp.name)
        resume = Resume(name=file.filename or "resume", parsed_text=parsed.text,
                        sections=json.dumps(parsed.sections))
        session.add(resume)
        session.commit()
        session.refresh(resume)
        return {"resume_id": resume.id, "sections": parsed.sections, "text": parsed.text}

    @app.post("/api/scan")
    def run_scan(body: ScanIn, session: Session = Depends(get_session)):
        resume = session.get(Resume, body.resume_id)
        jd = session.get(JobDescription, body.jd_id)
        if resume is None or jd is None:
            raise HTTPException(404, "resume or jd not found")
        result = score(resume.parsed_text, jd.raw_text, TAXO)
        alignment = [asdict(a) for a in result.alignment]

        sections = json.loads(resume.sections or "{}")
        diag = diagnose(resume.parsed_text, sections, jd_title=jd.title)
        subscores = {
            **result.subscores,
            **{cat: d["score"] for cat, d in diag.items()},
        }
        issues = {cat: d["issues"] for cat, d in diag.items()}

        scan = Scan(resume_id=resume.id, jd_id=jd.id, title=jd.title,
                    match_rate=result.match_rate,
                    subscores=json.dumps(subscores),
                    term_alignment=json.dumps(alignment),
                    issues=json.dumps(issues))
        session.add(scan)
        session.commit()
        session.refresh(scan)
        return {"scan_id": scan.id, "match_rate": result.match_rate,
                "subscores": subscores, "term_alignment": alignment,
                "issues": issues}

    @app.post("/api/suggest")
    def suggest(body: SuggestIn, session: Session = Depends(get_session)):
        scan = session.get(Scan, body.scan_id)
        if scan is None:
            raise HTTPException(404, "scan not found")
        alignment = json.loads(scan.term_alignment)
        match = next((a for a in alignment if a["term"] == body.term.lower()), None)
        term_type = match["type"] if match else TAXO.type_of(body.term)
        return {
            "term": body.term,
            "suggestions": suggest_phrasings(body.term, term_type),
            "auto_applied": False,
            "disclaimer": "Honest scaffolds only — fill the [brackets] with your "
                          "real experience. Never claim a skill you can't back up.",
        }

    @app.get("/api/history")
    def history(session: Session = Depends(get_session)):
        scans = session.exec(select(Scan).order_by(Scan.created_at.desc())).all()
        return [{"scan_id": s.id, "title": s.title, "match_rate": s.match_rate,
                 "created_at": s.created_at.isoformat()} for s in scans]

    @app.get("/api/scan/{scan_id}")
    def get_scan(scan_id: int, session: Session = Depends(get_session)):
        scan = session.get(Scan, scan_id)
        if scan is None:
            raise HTTPException(404, "scan not found")
        return {"scan_id": scan.id, "title": scan.title, "match_rate": scan.match_rate,
                "subscores": json.loads(scan.subscores),
                "term_alignment": json.loads(scan.term_alignment),
                "issues": json.loads(scan.issues or "{}"),
                "created_at": scan.created_at.isoformat()}

    return app
