"""Résumé section detection (spec §5) via heading heuristics."""
from __future__ import annotations

import re

# canonical -> heading keywords that map to it
_HEADINGS = {
    "SUMMARY": ["summary", "professional summary", "objective", "profile", "about"],
    "EXPERIENCE": ["experience", "work experience", "professional experience",
                   "employment", "work history"],
    "SKILLS": ["skills", "technical skills", "core skills", "technologies",
               "technical proficiencies"],
    "EDUCATION": ["education", "academic background"],
    "PROJECTS": ["projects", "selected projects", "personal projects"],
    "CERTIFICATIONS": ["certifications", "certificates", "licenses"],
}
# longest keyword first so 'work experience' wins over 'experience'
_LOOKUP = {kw: canon for canon, kws in _HEADINGS.items() for kw in kws}
_KEYWORDS = sorted(_LOOKUP, key=len, reverse=True)


def _heading_of(line: str) -> str | None:
    """Return canonical section if `line` is a heading, else None.

    A heading is a short line (no trailing prose) whose text matches a known
    keyword once leading bullets/colons are stripped.
    """
    stripped = re.sub(r"[\s:|•\-–—]+$", "", line.strip()).lower()
    stripped = re.sub(r"^[\s•\-–—]+", "", stripped)
    if len(stripped) > 40:
        return None
    for kw in _KEYWORDS:
        if stripped == kw:
            return _LOOKUP[kw]
    return None


def detect_sections(text: str) -> dict[str, str]:
    """Map canonical section name -> body text. Preamble (contact info) is HEADER."""
    sections: dict[str, list[str]] = {"HEADER": []}
    current = "HEADER"
    for line in text.splitlines():
        canon = _heading_of(line)
        if canon is not None:
            current = canon
            sections.setdefault(current, [])
        else:
            sections[current].append(line)
    return {name: "\n".join(lines).strip() for name, lines in sections.items()}
