"""Extraction (spec §5): count taxonomy-term frequency in a text,
collapsing aliases into their canonical form."""
from __future__ import annotations

import re

from app.scoring.normalize import normalize_term
from app.scoring.taxonomy import Taxonomy


def extract_terms(text: str, taxonomy: Taxonomy) -> dict[str, int]:
    """Return {canonical: frequency} for every taxonomy term found in text.

    Matching is word-boundary aware on normalized text, so multi-word terms
    ('apache kafka') and aliases ('k8s') count under their canonical, and
    substrings ('kafkaesque') do not false-positive.
    """
    norm = normalize_term(text)
    counts: dict[str, int] = {}
    # surface_forms yields longest-first; consume matched spans so an inner
    # token ('kafka') can't re-match text already claimed by a longer surface
    # ('apache kafka').
    for surface, canonical in taxonomy.surface_forms():
        pattern = r"\b" + re.escape(surface) + r"\b"
        n = len(re.findall(pattern, norm))
        if n:
            counts[canonical] = counts.get(canonical, 0) + n
            norm = re.sub(pattern, " ", norm)
    return counts
