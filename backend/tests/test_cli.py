"""M1 deliverable (spec §11): a CLI taking two text files and printing
match rate + gap list. This is the thing that replaces the manual scoring."""
import subprocess
import sys
from pathlib import Path

from app.scoring.taxonomy import default_taxonomy
from app.cli import format_report
from app.scoring.scorer import score

BACKEND = Path(__file__).resolve().parents[1]


def test_default_taxonomy_loads_shipped_skills():
    taxo = default_taxonomy()
    assert taxo.resolve("k8s") == "kubernetes"
    assert taxo.type_of("communication") == "soft"


def test_format_report_shows_match_rate_and_missing():
    taxo = default_taxonomy()
    result = score("I use Python.", "Need Python and Kafka and Airflow.", taxo)
    report = format_report(result)
    assert "Match Rate" in report
    assert "%" in report
    # missing hard skills should surface in the gap list
    assert "kafka" in report.lower()
    assert "airflow" in report.lower()


def test_cli_smoke_runs_on_two_files(tmp_path):
    resume = tmp_path / "resume.txt"
    jd = tmp_path / "jd.txt"
    resume.write_text("Senior engineer skilled in Python and Kafka.")
    jd.write_text("Looking for Python, Kafka, and Kubernetes experience.")

    proc = subprocess.run(
        [sys.executable, "-m", "app.cli", str(resume), str(jd)],
        cwd=BACKEND, capture_output=True, text=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert "Match Rate" in proc.stdout
    assert "kubernetes" in proc.stdout.lower()  # the missing term
