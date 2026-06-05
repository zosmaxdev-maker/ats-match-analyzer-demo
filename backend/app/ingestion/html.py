"""Minimal HTML -> text for JD content (spec §5). No external deps:
block tags become newlines, remaining tags are dropped, entities decoded,
all original whitespace (incl. newlines inside blocks) collapses to spaces."""
from __future__ import annotations

import html as _html
import re

_SENTINEL = "\x00"
_BLOCK = re.compile(
    r"</(p|div|li|ul|ol|tr|h[1-6]|section|article)\s*>|<br\s*/?>",
    re.IGNORECASE,
)
_TAG = re.compile(r"<[^>]+>")
_WS = re.compile(r"\s+")


def html_to_text(raw: str) -> str:
    text = _BLOCK.sub(_SENTINEL, raw)   # mark real line breaks first
    text = _TAG.sub("", text)
    text = _html.unescape(text)
    text = _WS.sub(" ", text)           # original newlines -> spaces
    lines = [ln.strip() for ln in text.split(_SENTINEL)]
    return "\n".join(ln for ln in lines if ln)
