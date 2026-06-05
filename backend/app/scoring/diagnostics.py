"""Rule-based diagnostics (spec §7): Searchability / Formatting / Recruiter Tips.
Each failing rule contributes one 'issue to fix'. Rules are transparent and
traceable — no magic scoring."""
from __future__ import annotations

import re

_EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_REQUIRED_SECTIONS = ["EXPERIENCE", "EDUCATION", "SKILLS"]
_NONSTANDARD_BULLETS = "➤✦◆▪‣⁃★●◦»"
_FIRST_PERSON = re.compile(r"\b(I|me|my|mine|we|our|ours|us)\b", re.IGNORECASE)
_QUANTIFIED = re.compile(r"\d+%|\$\s?\d|\b\d+(?:\.\d+)?\s?[kKmMbB]\b|\b\d{2,}\b")


def searchability_issues(text: str, sections: dict[str, str]) -> list[str]:
    issues: list[str] = []
    if not _EMAIL.search(sections.get("HEADER", "")) and not _EMAIL.search(text):
        issues.append("No email address found in the header.")
    for name in _REQUIRED_SECTIONS:
        if not sections.get(name, "").strip():
            issues.append(f"Missing a standard '{name.title()}' section.")
    return issues


def formatting_issues(text: str) -> list[str]:
    issues: list[str] = []
    lines_with_tabs = [ln for ln in text.splitlines() if "\t" in ln]
    if len(lines_with_tabs) >= 2 or any(ln.count("\t") >= 2 for ln in lines_with_tabs):
        issues.append("Looks like a multi-column / table layout (tabs) — some ATS parsers drop it.")
    if any(ch in text for ch in _NONSTANDARD_BULLETS):
        issues.append("Non-standard bullet characters — use plain '-' or '•'.")
    return issues


def recruiter_issues(text: str, title: str | None = None) -> list[str]:
    issues: list[str] = []
    if _FIRST_PERSON.search(text):
        issues.append("Uses first-person pronouns (I / we) — drop them in bullets.")
    if not _QUANTIFIED.search(text):
        issues.append("No quantified / measurable results — add numbers (%, $, scale).")
    if title and title.strip() and title.lower() not in text.lower():
        issues.append(f"The JD's job title ('{title}') does not appear on the résumé.")
    return issues


# total number of rules per category, for turning failing-rule counts into a %
_RULE_TOTALS = {"searchability": 4, "formatting": 2, "recruiter_tips": 3}


def diagnose(text: str, sections: dict[str, str], jd_title: str | None = None) -> dict:
    cats = {
        "searchability": searchability_issues(text, sections),
        "formatting": formatting_issues(text),
        "recruiter_tips": recruiter_issues(text, jd_title),
    }
    out = {}
    for k, v in cats.items():
        total = _RULE_TOTALS[k]
        out[k] = {
            "issues": v,
            "count": len(v),
            "score": round(100.0 * (total - min(len(v), total)) / total, 1),
        }
    return out
