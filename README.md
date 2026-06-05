# Resume ATS Match Analyzer

Local-first personal tool: score one résumé against one job description and see, on one screen, how well they match and exactly what to fix. A paywall-free, transparent take on Jobscan-style scanners. Full design in [`spec.md`](spec.md).

## Status — milestone progress

| Milestone | Scope | State |
|---|---|---|
| **M1** | Scoring core (CLI): normalize · taxonomy · extract · weight · scorer · gap list | ✅ done |
| **M2** | Ingestion: PDF/DOCX résumé parsing + section map; JD from Greenhouse/Lever/Ashby JSON + HTML strip | ✅ done |
| **M3** | API + persistence: FastAPI (resume/jd/scan/history) + SQLite via SQLModel | ✅ done |
| **M4** | Frontend: match-rate gauge, sub-score bars, skills table, highlighted skills | ✅ done |
| **M5** | Diagnostics: searchability / formatting / recruiter rule checks → "issues to fix" | ✅ done |
| **M6** | (stretch) honest suggest mode — fill-in scaffolds, never fabricates | ✅ done |

Built test-first (red → green → refactor).

## M1 — CLI scorer

![M1 CLI output](docs/screenshots/m1_cli.png)

```bash
cd backend
python -m app.cli <resume.txt> <jd.txt> [taxonomy.json]
```

Output: a weighted keyword **Match Rate**, hard/soft **sub-scores**, and a **gap list** of missing JD terms ranked by weight. Scoring (spec §7):

```
match_rate = 100 * Σ(weight_t for matched t) / Σ(weight_t for all JD t)
weight_t   = type_factor(t) * (1 + log2(jd_frequency_t))
type_factor: hard=3, soft=1, other=1.5
```

Matching is exact / alias (`K8s`↔`kubernetes`) / fuzzy ≥90 (typos).

## M2 — Ingestion

![M2 ingestion](docs/screenshots/m2_ingestion.png)

- **Résumé**: `parse_resume(path)` → plain text + section map (HEADER/SUMMARY/EXPERIENCE/SKILLS/EDUCATION) via heading heuristics. PDF (`pdfplumber`), DOCX (`python-docx`).
- **JD**: `parse_jd(payload, source)` for `greenhouse` / `lever` / `ashby` JSON → `{title, company, text}`, with HTML-entity decoding and tag stripping (`html_to_text`).
- End-to-end: ingest JD JSON + résumé DOCX → detect sections → M1 scorer.

## M3 — API + persistence

![M3 API smoke](docs/screenshots/m3_api.png)

FastAPI over SQLite (SQLModel). Run: `cd backend && PYTHONPATH=. uvicorn app.api.server:app`.

| Method & path | Purpose |
|---|---|
| `POST /api/jd` | ingest JD by `{text}` or `{url}` (Greenhouse/Lever/Ashby auto-detected) → terms |
| `POST /api/resume` | upload PDF/DOCX → `{resume_id, sections, text}` |
| `POST /api/scan` | `{resume_id, jd_id}` → match_rate, subscores, term_alignment |
| `GET /api/history` | list past scans |
| `GET /api/scan/{id}` | reload a stored scan |

Scans store `extracted_terms` / `term_alignment` as JSON snapshots, so history renders reproducibly (spec §6).

## M4 — Frontend

React + Vite + TypeScript + Tailwind, laid out like a Jobscan scanner: left rail with the SVG **Match Rate** gauge + sub-score bars ("N issues to fix"), main panel with **Skills Comparison** (Skill / Resume / Job Description table, missing terms flagged ✕) and **Highlighted Skills** (résumé with matched JD terms highlighted inline). No locked rows, no upsell.

| Skills Comparison | Highlighted Skills |
|---|---|
| ![M4 skills](docs/screenshots/m4_ui.png) | ![M4 highlight](docs/screenshots/m4_ui_highlight.png) |

A **Past scans** dropdown (spec §9) lists prior scans from `/api/history` and reloads any one via `/api/scan/{id}` — sub-scores and diagnostic issues are persisted, so history renders faithfully.

```bash
cd frontend && npm install && npm run dev      # proxies /api -> :8000
npm test                                        # 32 Vitest unit/component tests
```

> **Local DB:** SQLite lives at `backend/data/ats.db` (gitignored). There's no migration framework; `server.py` runs a tiny `ensure_schema()` on startup that adds any newly-added model columns to an existing DB, so an older file keeps working.

**Browser smoke** (`tools/browser_smoke.py`, Playwright/Chromium): launches the real UI, uploads a résumé, pastes a JD, clicks Scan, and asserts the gauge + skills table + ✕ markers render — then captures the screenshots above. Run with both servers up:

```bash
python tools/browser_smoke.py
```

## M5 — Diagnostics

![M5 five sub-scores](docs/screenshots/m5_ui.png)

Rule-based checks (`app/scoring/diagnostics.py`) feed the three non-keyword sub-scores, each failing rule = one "issue to fix" (spec §7):

- **Searchability** — email in header, standard EXPERIENCE/EDUCATION/SKILLS sections present.
- **Formatting** — multi-column/table (tab) layout, non-standard bullet characters.
- **Recruiter Tips** — no first-person pronouns, quantified results present, JD job title appears.

`/api/scan` now returns all five sub-scores plus an `issues` map grouped by category. Transparent: every issue is a named failing rule, not a magic number.

## M6 — Honest suggest mode (stretch)

![M6 suggest mode](docs/screenshots/m6_ui_suggest.png)

Each missing term gets an opt-in **✍ suggest** action. `POST /api/suggest {scan_id, term}` returns fill-in-the-blank bullet **scaffolds** — every suggestion contains `[placeholders]` you fill with your own real specifics. The engine **never fabricates experience** (spec §2, §8): it proposes structure, not invented facts, and `auto_applied` is always `false`. The panel carries the reminder: *"fill the [brackets] with your real experience — never claim a skill you can't back up."*

## Develop

```bash
python -m venv .venv && source .venv/bin/activate
pip install pytest rapidfuzz pillow
cd backend && pytest          # 33 tests
```

## Layout

```
backend/app/scoring/   # M1 core (normalize, taxonomy, extract, weight, scorer)
backend/app/cli.py     # M1 CLI entry
backend/tests/         # TDD test suite
tools/text_to_png.py   # render CLI output to a screenshot
docs/screenshots/      # milestone proof images
prototype/             # original untested prototype (reference only)
```
