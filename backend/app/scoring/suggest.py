"""M6 (stretch) suggest mode — honest phrasing scaffolds for a missing-but-true
skill (spec §8, §2). NEVER fabricates: every suggestion is a template with
[placeholders] the user fills with their own real specifics. Isolated and
opt-in; the API never auto-applies these.
"""
from __future__ import annotations

_HARD_TEMPLATES = [
    "Used {T} to [build / what], achieving [measurable result — %, $, scale].",
    "Built [system / feature] with {T}, [impact, e.g. cut latency by N%].",
    "[Designed / shipped] [project] leveraging {T} to [outcome].",
]
_SOFT_TEMPLATES = [
    "Demonstrated {t} by [specific situation → action you took].",
    "[Led / collaborated on] [project] requiring {t}, resulting in [outcome].",
]


def _title(term: str) -> str:
    return " ".join(w.capitalize() for w in term.split())


def suggest_phrasings(term: str, term_type: str) -> list[str]:
    """Honest, fill-in-the-blank bullet scaffolds for `term`. No invented facts."""
    if term_type == "soft":
        return [t.format(t=term.lower()) for t in _SOFT_TEMPLATES]
    return [t.format(T=_title(term)) for t in _HARD_TEMPLATES]
