"""End-to-end scoring core (spec §7). Aligns resume terms to JD terms
(exact / alias / fuzzy>=90), then:
    match_rate = 100 * sum(weight matched) / sum(weight all JD terms)
Subscores decompose by type. Every point is traceable to a matched/missing term."""
import pytest

from app.scoring.taxonomy import Taxonomy
from app.scoring.scorer import score

TAXO = Taxonomy({
    "kafka": {"aliases": ["apache kafka"], "type": "hard"},
    "kubernetes": {"aliases": ["k8s"], "type": "hard"},
    "python": {"aliases": [], "type": "hard"},
    "airflow": {"aliases": [], "type": "hard"},
    "communication": {"aliases": [], "type": "soft"},
})

JD = "Kafka and Kafka pipelines, Kubernetes, Python and communication. Airflow required."
RESUME = "I build with Kafka and Python. Strong communication skills."


def test_match_rate_is_weighted_overlap():
    # JD weights: kafka(hard,f2)=6, kubernetes(hard,f1)=3, python(hard,f1)=3,
    #             communication(soft,f1)=1, airflow(hard,f1)=3  => total 16
    # matched: kafka6 + python3 + communication1 = 10  => 100*10/16 = 62.5
    result = score(RESUME, JD, TAXO)
    assert result.match_rate == pytest.approx(62.5)


def test_hard_subscore():
    # hard total = 6+3+3+3 = 15 ; matched hard = kafka6+python3 = 9 => 60.0
    result = score(RESUME, JD, TAXO)
    assert result.subscores["hard_skills"] == pytest.approx(60.0)


def test_soft_subscore():
    result = score(RESUME, JD, TAXO)
    assert result.subscores["soft_skills"] == pytest.approx(100.0)


def test_missing_terms_listed():
    result = score(RESUME, JD, TAXO)
    missing = {a.term for a in result.alignment if not a.matched}
    assert missing == {"kubernetes", "airflow"}


def test_alignment_carries_counts():
    result = score(RESUME, JD, TAXO)
    kafka = next(a for a in result.alignment if a.term == "kafka")
    assert kafka.jd_count == 2
    assert kafka.resume_count == 1
    assert kafka.matched is True
    assert kafka.type == "hard"


def test_alias_counts_as_match():
    # JD says 'k8s', resume says 'Kubernetes' -> matched via canonical
    result = score("We run Kubernetes.", "Need k8s experience.", TAXO)
    k = next(a for a in result.alignment if a.term == "kubernetes")
    assert k.matched is True


def test_fuzzy_typo_counts_as_match():
    # resume typo 'Pythn' should fuzzy-match 'python' (>=90)
    result = score("Strong Pythn developer.", "Python required.", TAXO)
    p = next(a for a in result.alignment if a.term == "python")
    assert p.matched is True


def test_empty_jd_scores_zero_not_crash():
    result = score(RESUME, "", TAXO)
    assert result.match_rate == 0.0
