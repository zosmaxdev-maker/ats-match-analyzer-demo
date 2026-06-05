"""Term normalization — the alignment foundation (spec §5, §7)."""
import re

_WS = re.compile(r"\s+")


def normalize_term(text: str) -> str:
    """Lowercase, turn hyphens into spaces, collapse whitespace, strip."""
    text = text.lower().replace("-", " ")
    return _WS.sub(" ", text).strip()
