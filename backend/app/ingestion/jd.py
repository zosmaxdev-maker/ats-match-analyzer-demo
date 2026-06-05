"""JD ingestion from job-board JSON (spec §5): Greenhouse / Lever / Ashby."""
from __future__ import annotations

import html as _html
import re
from dataclasses import dataclass
from urllib.parse import urlparse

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


def detect_source(url: str) -> str:
    """Route a JD URL to its job-board parser by host."""
    host = (urlparse(url).hostname or "").lower()
    if "greenhouse.io" in host:
        return "greenhouse"
    if "lever.co" in host:
        return "lever"
    if "ashbyhq.com" in host:
        return "ashby"
    return "generic"


def _api_url(url: str, source: str) -> str:
    """Translate a public job URL into its JSON API endpoint where needed."""
    if source == "greenhouse":
        m = re.search(r"greenhouse\.io/(?:v1/boards/)?([^/]+)/jobs/(\d+)", url)
        if m and "boards-api" not in url:
            return f"https://boards-api.greenhouse.io/v1/boards/{m.group(1)}/jobs/{m.group(2)}"
    if source == "lever":
        m = re.search(r"lever\.co/(?:v0/postings/)?([^/]+)/([^/?]+)", url)
        if m and "api.lever.co" not in url:
            return f"https://api.lever.co/v0/postings/{m.group(1)}/{m.group(2)}"
    return url


def _generic(html: str) -> JobDescription:
    m = re.search(r"<title>(.*?)</title>", html, re.IGNORECASE | re.DOTALL)
    title = html_to_text(m.group(1)) if m else "Job Description"
    return JobDescription(title=title, company=None, text=html_to_text(html))


def fetch_jd(url: str) -> JobDescription:
    """Fetch a JD from a URL: structured JSON for known boards, HTML fallback."""
    import httpx

    source = detect_source(url)
    target = _api_url(url, source)
    resp = httpx.get(target, follow_redirects=True, timeout=15,
                     headers={"User-Agent": "ats-match-analyzer"})
    resp.raise_for_status()
    if source in _PARSERS:
        try:
            return parse_jd(resp.json(), source)
        except Exception:
            return _generic(resp.text)
    return _generic(resp.text)
