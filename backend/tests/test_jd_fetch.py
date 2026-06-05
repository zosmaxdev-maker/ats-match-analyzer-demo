"""JD source detection from a URL (spec §5). The network fetch itself is a thin
adapter (not unit-tested); the source-routing logic is pure and tested here."""
import pytest

from app.ingestion.jd import detect_source


@pytest.mark.parametrize("url,source", [
    ("https://boards.greenhouse.io/instacart/jobs/12345", "greenhouse"),
    ("https://boards-api.greenhouse.io/v1/boards/acme/jobs/9", "greenhouse"),
    ("https://jobs.lever.co/figma/abc-123", "lever"),
    ("https://api.lever.co/v0/postings/figma/abc-123", "lever"),
    ("https://jobs.ashbyhq.com/openai/some-role", "ashby"),
])
def test_detect_known_sources(url, source):
    assert detect_source(url) == source


def test_unknown_host_returns_generic():
    assert detect_source("https://careers.example.com/job/7") == "generic"
