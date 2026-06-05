"""JD ingestion from job-board JSON (spec §5): Greenhouse / Lever / Ashby."""
from __future__ import annotations

import html as _html
from dataclasses import dataclass

from app.ingestion.html import html_to_text


@dataclass
class JobDescription:
    title: str
    company: str | None
    text: str


def parse_greenhouse(payload: dict) -> JobDescription:
    # Greenhouse `content` is HTML-entity-encoded inside the JSON string,
    # so unescape once to recover the tags before stripping them.
    content = _html.unescape(payload.get("content", ""))
    return JobDescription(
        title=payload.get("title", ""),
        company=payload.get("company_name"),
        text=html_to_text(content),
    )


def parse_lever(payload: dict) -> JobDescription:
    parts = [payload.get("description", "")]
    for lst in payload.get("lists", []):
        parts.append(lst.get("text", ""))
        parts.append(lst.get("content", ""))
    return JobDescription(
        title=payload.get("text", ""),
        company=None,  # Lever postings don't carry a company name field
        text=html_to_text("\n".join(parts)),
    )


def parse_ashby(payload: dict) -> JobDescription:
    return JobDescription(
        title=payload.get("title", ""),
        company=payload.get("organizationName"),
        text=html_to_text(payload.get("descriptionHtml", "")),
    )


_PARSERS = {
    "greenhouse": parse_greenhouse,
    "lever": parse_lever,
    "ashby": parse_ashby,
}


def parse_jd(payload: dict, source: str) -> JobDescription:
    try:
        return _PARSERS[source](payload)
    except KeyError:
        raise ValueError(f"unknown JD source: {source!r}")
