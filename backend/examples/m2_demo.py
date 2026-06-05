"""M2 demo: ingest a JD (Greenhouse JSON) + a résumé (generated DOCX), detect
sections, then run the M1 scorer end-to-end. Prints proof for the milestone."""
import tempfile
from pathlib import Path

from docx import Document

from app.ingestion.jd import parse_jd
from app.ingestion.resume import parse_resume
from app.scoring.scorer import score
from app.scoring.taxonomy import default_taxonomy

GREENHOUSE = {
    "title": "Senior Software Engineer, Ads",
    "company_name": "Instacart",
    "content": "&lt;p&gt;Build &lt;b&gt;billing&lt;/b&gt; and ads systems.&lt;/p&gt;"
               "&lt;li&gt;Python, Kafka, Airflow&lt;/li&gt;"
               "&lt;li&gt;SQL and dbt for the data pipeline; Rails a plus&lt;/li&gt;"
               "&lt;li&gt;Strong communication and collaboration&lt;/li&gt;",
}

RESUME_LINES = [
    "Zetian Zheng", "ztn.zheng@gmail.com",
    "SUMMARY", "Senior engineer, distributed systems, 8 yrs.",
    "EXPERIENCE", "Built Kafka pipelines and data processing at scale.",
    "TECHNICAL SKILLS", "Python, Java, Kafka, Kubernetes, SQL",
    "EDUCATION", "B.S. Computer Science",
]


def main():
    with tempfile.TemporaryDirectory() as d:
        rpath = Path(d) / "resume.docx"
        doc = Document()
        for ln in RESUME_LINES:
            doc.add_paragraph(ln)
        doc.save(str(rpath))
        resume = parse_resume(rpath)

    jd = parse_jd(GREENHOUSE, "greenhouse")
    result = score(resume.text, jd.text, default_taxonomy())

    print("=== M2 Ingestion demo ===")
    print(f"JD source : greenhouse")
    print(f"JD title  : {jd.title}")
    print(f"JD company: {jd.company}")
    print(f"Résumé sections detected: {', '.join(sorted(resume.sections))}")
    print(f"  SKILLS -> {resume.sections.get('SKILLS', '')!r}")
    print()
    print(f"Match Rate: {result.match_rate:.1f}%  "
          f"(hard {result.subscores['hard_skills']:.0f}% / "
          f"soft {result.subscores['soft_skills']:.0f}%)")
    missing = sorted((a for a in result.alignment if not a.matched),
                     key=lambda a: a.weight, reverse=True)
    print("Missing JD terms: " + ", ".join(a.term for a in missing))


if __name__ == "__main__":
    main()
