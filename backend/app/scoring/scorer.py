"""Scoring core (spec §7): align resume terms to JD terms and score.

match_rate = 100 * sum(weight_t for matched t) / sum(weight_t for all JD t)
Matching is exact (via canonical/alias from extraction) or fuzzy >=90 for typos.
Every alignment row is traceable, so the UI can show exactly what matched/missed.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from rapidfuzz import fuzz

from app.scoring.extract import extract_terms
from app.scoring.normalize import normalize_term
from app.scoring.taxonomy import Taxonomy
from app.scoring.weight import term_weight

FUZZY_THRESHOLD = 90


@dataclass
class TermAlignment:
    term: str            # canonical JD term
    type: str            # hard / soft / other
    jd_count: int
    resume_count: int
    matched: bool
    weight: float


@dataclass
class ScanResult:
    match_rate: float
    subscores: dict
    alignment: list = field(default_factory=list)


def _rate(matched_weight: float, total_weight: float) -> float:
    if total_weight <= 0:
        return 0.0
    return 100.0 * matched_weight / total_weight


def _fuzzy_present(canonical: str, resume_tokens: set[str]) -> bool:
    return any(fuzz.ratio(canonical, tok) >= FUZZY_THRESHOLD for tok in resume_tokens)


def score(resume_text: str, jd_text: str, taxonomy: Taxonomy) -> ScanResult:
    jd_counts = extract_terms(jd_text, taxonomy)
    resume_counts = extract_terms(resume_text, taxonomy)
    resume_tokens = set(normalize_term(resume_text).split())

    alignment: list[TermAlignment] = []
    for term, jd_count in jd_counts.items():
        ttype = taxonomy.type_of(term)
        rcount = resume_counts.get(term, 0)
        matched = rcount > 0 or _fuzzy_present(term, resume_tokens)
        alignment.append(TermAlignment(
            term=term,
            type=ttype,
            jd_count=jd_count,
            resume_count=rcount,
            matched=matched,
            weight=term_weight(ttype, jd_count),
        ))

    total = sum(a.weight for a in alignment)
    matched_w = sum(a.weight for a in alignment if a.matched)

    def sub(t: str) -> float:
        rows = [a for a in alignment if a.type == t]
        return _rate(
            sum(a.weight for a in rows if a.matched),
            sum(a.weight for a in rows),
        )

    return ScanResult(
        match_rate=round(_rate(matched_w, total), 4),
        subscores={"hard_skills": sub("hard"), "soft_skills": sub("soft")},
        alignment=alignment,
    )
