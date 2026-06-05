"""JD ingestion from structured job-board JSON (spec §5). Greenhouse/Lever/Ashby
each expose a clean content field; we extract title, company, and plain text.
Tested on representative payloads — no network in unit tests."""
from app.ingestion.jd import parse_greenhouse, parse_lever, parse_ashby, parse_jd

# Greenhouse content is HTML-entity-encoded inside the JSON string.
GREENHOUSE = {
    "title": "Senior Software Engineer, Ads",
    "company_name": "Instacart",
    "content": "&lt;p&gt;Build &lt;b&gt;Kafka&lt;/b&gt; pipelines.&lt;/p&gt;"
               "&lt;li&gt;Airflow&lt;/li&gt;",
    "location": {"name": "San Francisco"},
}

LEVER = {
    "text": "Staff Engineer, Data",
    "categories": {"team": "Engineering", "location": "Remote"},
    "description": "<div>We use Python and dbt.</div>",
    "lists": [{"text": "Requirements", "content": "<li>Rails</li><li>SQL</li>"}],
}

ASHBY = {
    "title": "Backend Engineer",
    "organizationName": "Acme",
    "descriptionHtml": "<p>Distributed systems with <b>Go</b>.</p>",
    "location": "NYC",
}


def test_greenhouse_title_and_company():
    jd = parse_greenhouse(GREENHOUSE)
    assert jd.title == "Senior Software Engineer, Ads"
    assert jd.company == "Instacart"


def test_greenhouse_decodes_double_encoded_html():
    jd = parse_greenhouse(GREENHOUSE)
    assert "Kafka pipelines" in jd.text
    assert "Airflow" in jd.text
    assert "<" not in jd.text  # no leftover tags or entities


def test_lever_title_and_body_includes_lists():
    jd = parse_lever(LEVER)
    assert jd.title == "Staff Engineer, Data"
    assert "Python and dbt" in jd.text
    assert "Rails" in jd.text and "SQL" in jd.text


def test_ashby_title_company_text():
    jd = parse_ashby(ASHBY)
    assert jd.title == "Backend Engineer"
    assert jd.company == "Acme"
    assert "Distributed systems with Go" in jd.text


def test_dispatch_by_source():
    assert parse_jd(GREENHOUSE, "greenhouse").company == "Instacart"
    assert parse_jd(LEVER, "lever").title == "Staff Engineer, Data"
    assert parse_jd(ASHBY, "ashby").company == "Acme"


def test_dispatch_unknown_source_raises():
    import pytest
    with pytest.raises(ValueError):
        parse_jd({}, "workday")
