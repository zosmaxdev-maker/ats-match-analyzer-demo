# Resume ATS Match Analyzer — Design Doc

**Author:** Zetian Zheng
**Status:** Draft v1
**Last updated:** 2026-06-05
**Scope:** Single-user personal tool (local-first), Python (FastAPI) backend + React frontend

---

## 1. Overview

A personal web tool that scores one of my resumes against a specific job description and shows, in one screen, how well they match and exactly what to fix. It replicates the useful parts of Jobscan-style scanners (a single **Match Rate** number, a **skill-by-skill comparison table**, and a handful of **diagnostic sub-scores**) without the paywall, the locked rows, or the upsells — and it runs on my own machine against my own files.

The core insight is that real employer ATSs (Greenhouse, Workday, Taleo) rank candidates primarily on **keyword overlap with the JD**, weighted toward hard skills that appear often. So the tool's job is to (1) extract the JD's important terms, (2) extract what my resume actually says, (3) align them with light normalization (case, hyphens, synonyms, plurals), and (4) report a transparent, reproducible score plus an actionable gap list.

I already have a working prototype of the scoring logic (weighted keyword matching in Python). This doc formalizes it into a reusable tool.

## 2. Goals and Non-Goals

**Goals.** Produce a single match-rate percentage that correlates with keyword-based ATS ranking. Show a skills-comparison table with per-term counts in both resume and JD, like the screenshot. Break the score into interpretable sub-categories (Searchability, Hard Skills, Soft Skills, Formatting, Recruiter Tips). Accept a resume as PDF or DOCX and a JD as pasted text or a job-board URL (Greenhouse/Lever/Ashby supported via their public JSON, with a generic HTML fallback). Be fully transparent: every point in the score must be traceable to a matched or missing term. Run locally with no account system and no external data sharing.

**Non-Goals.** No multi-tenant accounts, billing, or "unlock premium" mechanics — it's just for me. No attempt to perfectly emulate any one vendor's proprietary algorithm; I want a defensible, honest approximation. No automatic rewriting of my resume in v1 (an "AI Optimize" suggestion mode is a stretch goal, kept clearly separate so it never silently fabricates experience). No browser-extension or mobile build.

## 3. Users and Primary Use Cases

The only user is me, running it before submitting an application. The main loop is: pick a JD, pick the resume variant I plan to send, scan, read the gap list, decide whether to honestly add missing-but-true keywords, re-scan, and submit when I'm comfortable with the number. A secondary use is comparing two resume variants against the same JD to decide which to send.

## 4. System Architecture

The system is three layers with a clear data flow:

```
┌─────────────┐     ┌──────────────────────────────────────────┐     ┌─────────────┐
│  React SPA  │────▶│  FastAPI backend                         │────▶│  SQLite     │
│  (Vite)     │◀────│                                          │◀────│  (scans,    │
│             │     │  /parse_resume  /fetch_jd  /scan  /history│     │   history)  │
└─────────────┘     │                                          │     └─────────────┘
                    │  Pipeline:                               │
                    │   ingest → extract → normalize → align   │
                    │   → score → diagnose                     │
                    │                                          │
                    │  Libs: pdfplumber/python-docx, spaCy,    │
                    │  rapidfuzz, a skills taxonomy (JSON)      │
                    └──────────────────────────────────────────┘
```

The backend is the brain; the frontend is a thin rendering and interaction layer. SQLite persists past scans so I can see history and diff variants. Everything runs from a single `docker compose up` or two local processes (`uvicorn` + `vite`).

## 5. Core Components

**Document ingestion.** Resume parsing handles two formats: PDF via `pdfplumber` (good at preserving reading order and tables) and DOCX via `python-docx`. Both produce a normalized plain-text string plus a lightweight section map (SUMMARY / EXPERIENCE / SKILLS / EDUCATION) detected by heading heuristics, because some sub-scores care *where* a term appears (a skill only in the SKILLS list is weaker than one demonstrated in an experience bullet).

**JD ingestion.** The cleanest path is structured job-board APIs: Greenhouse (`boards-api.greenhouse.io/v1/boards/{org}/jobs/{id}`), Lever, and Ashby all expose JSON with a clean `content`/description field — I already use the Greenhouse one. For arbitrary URLs, fall back to fetching and stripping HTML to text. Pasted text is always accepted as the lowest-friction option.

**Keyword & skill extraction.** This is the heart. From the JD I extract candidate terms via: (a) a curated **skills taxonomy** (a JSON dictionary of canonical skills + aliases, e.g. `{"kafka": ["apache kafka"], "k8s": ["kubernetes"]}`), (b) noun-phrase chunking with spaCy for multi-word terms the taxonomy misses, and (c) a frequency count so terms repeated in the JD get higher weight (matching the screenshot's "appears most frequently" tip). Each extracted term is tagged **hard skill**, **soft skill**, or **other**, and assigned a JD frequency. The same extraction runs over the resume to get resume-side counts.

**Scoring engine.** Aligns resume terms to JD terms with normalization (lowercase, hyphen→space, simple lemmatization, alias resolution, and `rapidfuzz` fuzzy match ≥ 90 for typos), then computes the weighted match rate and sub-scores (Section 7).

**Diagnostics.** Turns the aligned result into the UI's actionable pieces: the comparison table, the missing-skills list, and rule-based checks for formatting/searchability (e.g., "no email found in header," "uses a table for skills — some ATS parsers drop tables," "date format inconsistent").

## 6. Data Model

A scan is the central record; it references a resume snapshot and a JD snapshot so results are reproducible even after I edit files.

| Entity | Key fields |
|---|---|
| `resume` | id, name, source_path, parsed_text, sections (JSON), created_at |
| `job_description` | id, title, company, source_url, raw_text, extracted_terms (JSON), created_at |
| `scan` | id, resume_id, jd_id, match_rate, subscores (JSON), term_alignment (JSON), created_at |
| `term_alignment` (embedded) | term, canonical, type (hard/soft/other), jd_count, resume_count, matched (bool), weight |

`extracted_terms` and `term_alignment` are stored as JSON blobs inside the scan so a historical scan always renders exactly as it did, regardless of later taxonomy changes.

## 7. Scoring Algorithm

The headline **Match Rate** is a weighted keyword-overlap score, deliberately transparent:

```
match_rate = 100 * Σ(weight_t for matched terms t) / Σ(weight_t for all JD terms t)
```

where each JD term's weight combines its type and its JD frequency:

```
weight_t = type_factor(t) * (1 + log2(jd_frequency_t))
type_factor: hard_skill = 3,  soft_skill = 1,  other = 1.5
```

The `log2(frequency)` term means a skill the JD mentions three times counts more than one mentioned once — mirroring the screenshot's emphasis on frequency — without letting a single repeated word dominate. Fuzzy/alias matches count as full matches; a term found only in the SKILLS section counts at 0.8 (a small "claimed but not demonstrated" discount).

The five **sub-scores** decompose the diagnosis the way the screenshot does:

- **Hard Skills** — match rate computed over hard-skill terms only. This is the number that matters most.
- **Soft Skills** — match rate over soft-skill terms (communication, ownership, collaboration, etc.).
- **Searchability** — rule checks an ATS parser cares about: contact info present and in the header, standard section headings, job titles and dates parseable, resume is text (not an image), reasonable length.
- **Formatting** — penalizes things that break parsers: multi-column layouts, skills/experience inside tables, headers/footers holding key info, non-standard bullets, exotic fonts.
- **Recruiter Tips** — softer best-practice nudges: presence of measurable results, JD's exact job title appearing on the resume, word-count band, no first-person pronouns.

Each sub-score yields a count of "issues to fix" (the failing rules), so the left rail reads like the screenshot. The overall Match Rate is the hard+soft weighted keyword score; sub-scores are shown alongside but don't silently re-weight the headline number (transparency over a magic composite).

A worked example: against the Instacart Senior SWE Ads JD, my current resume scores ~91 on the hard-skill keyword match, with `billing`, `DBT`, `Airflow`, `Rails` as the missing JD terms — exactly the gap list this tool should surface.

## 8. API Specification

The backend exposes a small REST surface:

| Method & path | Purpose | Body / params → returns |
|---|---|---|
| `POST /api/resume` | Upload & parse a resume | multipart file → `{resume_id, sections, text}` |
| `POST /api/jd` | Ingest a JD | `{url}` or `{text}` → `{jd_id, title, company, extracted_terms}` |
| `POST /api/scan` | Score a resume against a JD | `{resume_id, jd_id}` → `{match_rate, subscores, term_alignment, issues}` |
| `GET /api/history` | List past scans | → `[{scan_id, title, match_rate, created_at}]` |
| `GET /api/scan/{id}` | Reload a stored scan | → full scan object |
| `POST /api/suggest` *(stretch)* | Draft honest bullet phrasings for missing-but-true skills | `{scan_id, term}` → `[suggestions]` |

`/api/suggest` is intentionally isolated and never auto-applies; it only proposes phrasings I can accept, keeping the "never fabricate experience" rule intact.

## 9. Frontend / UI

A single-page React app (Vite + TypeScript) laid out like the screenshot: a left rail with the circular **Match Rate** gauge (an SVG ring), the five sub-score bars each labeled with "N issues to fix," and Upload/Rescan controls; a main panel with two tabs, **Skills Comparison** (the `Skill | Resume | Job Description` count table, sortable by JD frequency, missing terms flagged with a red ✕) and **Highlighted Skills** (the resume rendered with matched JD terms highlighted inline). No locked rows, no upsell banner. State is just the current `scan` object from `/api/scan`; a history dropdown loads prior scans. Charting is light enough to hand-roll in SVG (gauge + bars) or use Recharts if I want hover detail.

## 10. Tech Stack and Deployment

Backend: Python 3.12, FastAPI, `pdfplumber`, `python-docx`, `spaCy` (`en_core_web_sm`), `rapidfuzz`, SQLite via SQLModel. Frontend: React + Vite + TypeScript + Tailwind, Recharts optional. Packaged as `docker compose` with a backend and frontend service, or run locally with `uvicorn app:app` and `npm run dev`. Because it's single-user and local, there's no auth, and the SQLite file lives next to the code. The skills taxonomy is a checked-in JSON file I can extend over time as I see terms the extractor misses.

## 11. Milestones

A pragmatic build order that gets value fastest:

- **M1 — Scoring core (CLI).** Port the existing weighted-keyword scorer into a clean module with the taxonomy, normalization, and the Section 7 formula. Input: two text files. Output: match rate + gap list. This alone replaces what I do manually.
- **M2 — Ingestion.** PDF/DOCX resume parsing with section detection; JD ingestion from Greenhouse/Lever/Ashby JSON + paste fallback.
- **M3 — API + persistence.** Wrap the core in FastAPI, add SQLite history.
- **M4 — Frontend.** Match-rate gauge, sub-score bars, skills-comparison table, highlighted-skills view.
- **M5 — Diagnostics polish.** Formatting/searchability/recruiter rule checks feeding the "issues to fix" counts.
- **M6 (stretch) — Suggest mode.** Isolated, opt-in honest phrasing suggestions for missing-but-true skills.

## 12. Risks and Open Questions

The biggest risk is **extraction quality**: a thin taxonomy will miss skills and produce a misleadingly low score, so the taxonomy needs steady curation and the noun-phrase fallback needs tuning. **Synonym/alias coverage** is the other accuracy lever (e.g., "K8s" ↔ "Kubernetes," "RoR" ↔ "Rails"). There's a known **false-positive class** where a resume legitimately demonstrates a skill in prose that the term-matcher misses; the SKILLS-section discount and fuzzy matching mitigate but won't eliminate it. Finally, I should treat the headline number as a *guide, not gospel* — its purpose is to direct honest edits, never to justify keyword-stuffing or fabricating experience, which both real recruiters and interviews will catch.

**Open questions:** Do I want a Chrome bookmarklet later to one-click-scan a JD page? Should history support tagging scans by application status to double as a light pipeline tracker (it could read/write my existing `jobs_pipeline.json`)?
