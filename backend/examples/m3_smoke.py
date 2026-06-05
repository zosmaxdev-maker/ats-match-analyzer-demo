"""M3 live-server smoke: drive the running uvicorn API end-to-end over HTTP
(jd -> resume -> scan -> history -> reload) and print proof."""
import io
import sys

import httpx
from docx import Document

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"


def resume_bytes():
    doc = Document()
    for ln in ["Zetian Zheng", "ztn.zheng@gmail.com",
               "SUMMARY", "Senior engineer, distributed systems.",
               "EXPERIENCE", "Built Kafka pipelines and data processing at scale.",
               "TECHNICAL SKILLS", "Python, Java, Kafka, Kubernetes, SQL",
               "EDUCATION", "B.S. Computer Science"]:
        doc.add_paragraph(ln)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def main():
    c = httpx.Client(base_url=BASE, timeout=20)
    jd = c.post("/api/jd", json={
        "title": "Senior SWE, Ads",
        "text": "Build billing and ads systems. Python, Kafka, Airflow required. "
                "SQL and dbt for the data pipeline; Rails a plus. "
                "Strong communication and collaboration.",
    }).json()
    res = c.post("/api/resume", files={
        "file": ("resume.docx", resume_bytes(),
                 "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
    }).json()
    scan = c.post("/api/scan", json={"resume_id": res["resume_id"], "jd_id": jd["jd_id"]}).json()
    hist = c.get("/api/history").json()
    reload = c.get(f"/api/scan/{scan['scan_id']}").json()

    print("=== M3 API end-to-end smoke (live uvicorn) ===")
    print(f"POST /api/jd      -> jd_id={jd['jd_id']}  title={jd['title']!r}")
    print(f"                     extracted_terms: {len(jd['extracted_terms'])} terms")
    print(f"POST /api/resume  -> resume_id={res['resume_id']}  "
          f"sections={', '.join(sorted(res['sections']))}")
    print(f"POST /api/scan    -> scan_id={scan['scan_id']}  "
          f"match_rate={scan['match_rate']}%  subscores={scan['subscores']}")
    missing = [t["term"] for t in scan["term_alignment"] if not t["matched"]]
    print(f"                     missing: {', '.join(missing)}")
    print(f"GET  /api/history -> {len(hist)} scan(s); latest = "
          f"#{hist[0]['scan_id']} {hist[0]['title']!r} @ {hist[0]['match_rate']}%")
    print(f"GET  /api/scan/{scan['scan_id']} -> reloaded ok, match_rate={reload['match_rate']}%")


if __name__ == "__main__":
    main()
