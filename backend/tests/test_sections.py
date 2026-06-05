"""Section detection (spec §5): split résumé plain text into a section map
by heading heuristics. Some sub-scores care WHERE a term appears (a skill only
in SKILLS is weaker than one demonstrated in EXPERIENCE)."""
from app.ingestion.sections import detect_sections

RESUME = """Zetian Zheng
ztn.zheng@gmail.com | San Francisco, CA

SUMMARY
Senior software engineer with 8 years of experience.

Work Experience
Staff Engineer, Acme — built Kafka pipelines.

TECHNICAL SKILLS
Python, Java, Kafka, Kubernetes

Education
B.S. Computer Science, Some University
"""


def test_detects_known_sections():
    secs = detect_sections(RESUME)
    assert set(secs) >= {"HEADER", "SUMMARY", "EXPERIENCE", "SKILLS", "EDUCATION"}


def test_header_holds_contact_preamble():
    secs = detect_sections(RESUME)
    assert "ztn.zheng@gmail.com" in secs["HEADER"]


def test_heading_synonym_maps_to_canonical():
    # 'Work Experience' -> EXPERIENCE
    secs = detect_sections(RESUME)
    assert "Kafka pipelines" in secs["EXPERIENCE"]


def test_case_insensitive_heading():
    # 'TECHNICAL SKILLS' -> SKILLS
    secs = detect_sections(RESUME)
    assert "Kubernetes" in secs["SKILLS"]


def test_body_excludes_the_heading_line():
    secs = detect_sections(RESUME)
    assert "SUMMARY" not in secs["SUMMARY"]
    assert "8 years" in secs["SUMMARY"]


def test_plain_text_without_headings_is_all_header():
    secs = detect_sections("just some text with no headings at all")
    assert secs["HEADER"].strip() == "just some text with no headings at all"
