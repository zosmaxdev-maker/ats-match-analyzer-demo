"""Résumé ingestion (spec §5): PDF via pdfplumber, DOCX via python-docx, each
producing plain text + a section map. Fixtures are generated in-test so there
is no committed personal data."""
from docx import Document
from fpdf import FPDF

from app.ingestion.resume import parse_resume, parse_docx, parse_pdf

LINES = [
    "Zetian Zheng",
    "ztn.zheng@gmail.com",
    "SKILLS",
    "Python, Kafka, Kubernetes",
    "EXPERIENCE",
    "Staff Engineer building data pipelines.",
]


def _make_docx(path):
    doc = Document()
    for ln in LINES:
        doc.add_paragraph(ln)
    doc.save(str(path))


def _make_pdf(path):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("helvetica", size=12)
    for ln in LINES:
        pdf.cell(0, 10, text=ln, new_x="LMARGIN", new_y="NEXT")
    pdf.output(str(path))


def test_parse_docx_text(tmp_path):
    p = tmp_path / "r.docx"
    _make_docx(p)
    text = parse_docx(p)
    assert "Python, Kafka, Kubernetes" in text


def test_parse_pdf_text(tmp_path):
    p = tmp_path / "r.pdf"
    _make_pdf(p)
    text = parse_pdf(p)
    assert "Kafka" in text


def test_parse_resume_docx_returns_text_and_sections(tmp_path):
    p = tmp_path / "r.docx"
    _make_docx(p)
    parsed = parse_resume(p)
    assert "Kafka" in parsed.text
    assert "Kubernetes" in parsed.sections["SKILLS"]
    assert "data pipelines" in parsed.sections["EXPERIENCE"]


def test_parse_resume_dispatches_by_extension(tmp_path):
    p = tmp_path / "r.pdf"
    _make_pdf(p)
    parsed = parse_resume(p)
    assert "Python" in parsed.text


def test_unsupported_extension_raises(tmp_path):
    import pytest
    p = tmp_path / "r.txt"
    p.write_text("hi")
    with pytest.raises(ValueError):
        parse_resume(p)
