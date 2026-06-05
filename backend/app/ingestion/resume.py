"""Résumé ingestion (spec §5): PDF/DOCX -> plain text + section map."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pdfplumber
from docx import Document

from app.ingestion.sections import detect_sections


@dataclass
class ParsedResume:
    text: str
    sections: dict


def parse_docx(path: str | Path) -> str:
    doc = Document(str(path))
    return "\n".join(p.text for p in doc.paragraphs)


def parse_pdf(path: str | Path) -> str:
    out = []
    with pdfplumber.open(str(path)) as pdf:
        for page in pdf.pages:
            out.append(page.extract_text() or "")
    return "\n".join(out)


def parse_resume(path: str | Path) -> ParsedResume:
    suffix = Path(path).suffix.lower()
    if suffix == ".docx":
        text = parse_docx(path)
    elif suffix == ".pdf":
        text = parse_pdf(path)
    else:
        raise ValueError(f"unsupported résumé format: {suffix!r} (use .pdf or .docx)")
    return ParsedResume(text=text, sections=detect_sections(text))
