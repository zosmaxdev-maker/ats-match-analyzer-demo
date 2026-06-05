"""JD content from job boards arrives as HTML (often entity-encoded).
html_to_text strips tags, decodes entities, and keeps block boundaries as
newlines so section/term extraction sees clean text (spec §5)."""
from app.ingestion.html import html_to_text


def test_strips_tags():
    assert html_to_text("<p>Hello <b>world</b></p>") == "Hello world"


def test_decodes_entities():
    assert html_to_text("Python &amp; Kafka &lt;3") == "Python & Kafka <3"


def test_block_tags_become_newlines():
    out = html_to_text("<li>Python</li><li>Kafka</li>")
    assert "Python" in out and "Kafka" in out
    assert out.splitlines() == ["Python", "Kafka"]


def test_collapses_inline_whitespace():
    assert html_to_text("<p>a    b\n\tc</p>") == "a b c"


def test_plain_text_passthrough():
    assert html_to_text("just text") == "just text"
