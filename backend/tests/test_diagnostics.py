"""M5 diagnostics (spec §7): rule-based checks producing 'issues to fix' for the
Searchability / Formatting / Recruiter sub-scores. Each failing rule is one issue."""
from app.scoring.diagnostics import (
    searchability_issues,
    formatting_issues,
    recruiter_issues,
    diagnose,
)

GOOD_SECTIONS = {
    "HEADER": "Zetian Zheng\nztn.zheng@gmail.com | (415) 555-0100",
    "SUMMARY": "Senior engineer.",
    "EXPERIENCE": "Built Kafka pipelines; cut latency by 40% and saved $2M.",
    "SKILLS": "Python, Kafka",
    "EDUCATION": "B.S. Computer Science",
}
GOOD_TEXT = "\n".join(GOOD_SECTIONS.values())


# ---- Searchability ----
def test_searchability_flags_missing_email():
    secs = {**GOOD_SECTIONS, "HEADER": "Zetian Zheng"}
    issues = searchability_issues("\n".join(secs.values()), secs)
    assert any("email" in i.lower() for i in issues)


def test_searchability_flags_missing_standard_section():
    secs = {k: v for k, v in GOOD_SECTIONS.items() if k != "EXPERIENCE"}
    issues = searchability_issues("\n".join(secs.values()), secs)
    assert any("experience" in i.lower() for i in issues)


def test_searchability_clean_resume_has_no_issues():
    assert searchability_issues(GOOD_TEXT, GOOD_SECTIONS) == []


# ---- Formatting ----
def test_formatting_flags_tab_columns():
    text = "Python\tKafka\tKubernetes\nJava\tGo\tRust"
    assert any("column" in i.lower() or "table" in i.lower()
               for i in formatting_issues(text))


def test_formatting_flags_nonstandard_bullets():
    assert any("bullet" in i.lower() for i in formatting_issues("➤ did things\n✦ more"))


def test_formatting_clean_resume_has_no_issues():
    assert formatting_issues(GOOD_TEXT) == []


# ---- Recruiter ----
def test_recruiter_flags_first_person():
    assert any("first-person" in i.lower() or "pronoun" in i.lower()
               for i in recruiter_issues("I built systems. I led teams.", title="SWE"))


def test_recruiter_flags_no_quantified_results():
    issues = recruiter_issues("Built systems and led teams.", title="SWE")
    assert any("quantif" in i.lower() or "measur" in i.lower() for i in issues)


def test_recruiter_rewards_quantified_results():
    issues = recruiter_issues("Cut latency by 40% and saved $2M for 10M users.", title="SWE")
    assert not any("quantif" in i.lower() or "measur" in i.lower() for i in issues)


# ---- aggregate ----
def test_diagnose_returns_counts_per_category():
    diag = diagnose(GOOD_TEXT, GOOD_SECTIONS, jd_title="Senior Engineer")
    assert set(diag) == {"searchability", "formatting", "recruiter_tips"}
    for v in diag.values():
        assert "issues" in v and "count" in v
        assert v["count"] == len(v["issues"])
