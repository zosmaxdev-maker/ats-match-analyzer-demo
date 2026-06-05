"""M4 browser smoke test: drive the real React UI in headless Chromium against
the live backend, assert it renders a scan, and screenshot it.

Run with both servers up:
    python tools/browser_smoke.py [frontend_url] [out.png]
"""
import sys
import tempfile
from pathlib import Path

from docx import Document
from playwright.sync_api import expect, sync_playwright

URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:5173"
OUT = sys.argv[2] if len(sys.argv) > 2 else "docs/screenshots/m4_ui.png"

RESUME_LINES = [
    "Zetian Zheng", "ztn.zheng@gmail.com | San Francisco, CA",
    "SUMMARY",
    "Senior software engineer, 8 years building distributed systems and microservices.",
    "EXPERIENCE",
    "Staff Engineer — built Kafka pipelines, data processing, and REST APIs on Kubernetes.",
    "Strong debugging, communication, and leadership across teams.",
    "TECHNICAL SKILLS",
    "Python, Java, Kafka, Kubernetes, SQL, Docker, AWS, microservices, distributed systems",
    "EDUCATION", "B.S. Computer Science",
]

JD_TEXT = (
    "Senior Software Engineer. We need strong software engineering and distributed "
    "systems experience. Required: Python, Kafka, Kubernetes, SQL, microservices, "
    "REST API design, debugging, and excellent communication and collaboration. "
    "Bonus: Airflow and dbt for the data pipeline."
)


def make_resume(path: Path):
    doc = Document()
    for ln in RESUME_LINES:
        doc.add_paragraph(ln)
    doc.save(str(path))


def main():
    with tempfile.TemporaryDirectory() as d:
        resume = Path(d) / "resume.docx"
        make_resume(resume)

        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 1280, "height": 860})
            page.goto(URL, wait_until="networkidle")

            # empty state
            expect(page.get_by_role("heading", name="ATS Match Analyzer")).to_be_visible()

            # drive the flow
            page.set_input_files("input[type=file]", str(resume))
            page.get_by_placeholder("job description").fill(JD_TEXT)
            page.get_by_role("button", name="Scan").click()

            # wait for a real score to render (gauge text leaves 0%)
            page.wait_for_function(
                "() => { const el = [...document.querySelectorAll('span')]"
                ".find(s => /^\\d+%$/.test(s.textContent)); return el && el.textContent !== '0%'; }",
                timeout=15000,
            )
            page.wait_for_selector("table")

            body = page.inner_text("body")
            assert "Match Rate" in body, "Match Rate label missing"
            assert "✕" in body, "expected at least one missing-term marker"
            for label in ["Hard Skills", "Soft Skills", "Searchability",
                          "Formatting", "Recruiter Tips"]:
                assert label in body, f"sub-score '{label}' missing"
            assert "issue" in body, "expected an 'issues to fix' count"
            # history dropdown appears once a scan has been persisted (spec §9)
            assert "Past scans" in body, "history picker missing after scan"
            assert page.get_by_role("combobox", name="Scan history").count(), "no history select"
            print("History picker OK — past scans listed.")
            gauge = page.locator("span").filter(has_text="%").first.inner_text()
            print(f"Browser smoke OK — gauge shows {gauge}; skills table + ✕ markers present.")

            Path(OUT).parent.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=OUT, full_page=True)
            print(f"screenshot -> {OUT}")

            # M6: opt-in honest-phrasing suggestion for a missing term
            suggest_btn = page.get_by_role("button", name="Suggest phrasing for airflow")
            if suggest_btn.count():
                suggest_btn.first.click()
                page.wait_for_selector("text=Honest phrasing")
                panel = page.inner_text("body")
                assert "[" in panel, "suggestion scaffold should contain a [placeholder]"
                assert "Never claim a skill" in panel, "anti-fabrication disclaimer missing"
                print("Suggest mode OK — honest scaffolds with placeholders shown.")
                sg = OUT.replace(".png", "_suggest.png")
                page.screenshot(path=sg, full_page=True)
                print(f"screenshot -> {sg}")

            # also capture the Highlighted Skills tab
            page.get_by_role("button", name="Highlighted Skills").click()
            page.wait_for_selector("mark")
            hl = OUT.replace(".png", "_highlight.png")
            page.screenshot(path=hl, full_page=True)
            print(f"screenshot -> {hl}")
            browser.close()


if __name__ == "__main__":
    main()
