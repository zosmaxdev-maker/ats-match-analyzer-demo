"""Extraction (spec §5): scan text for taxonomy terms and count frequency,
collapsing aliases into their canonical. Frequency feeds the log2 weight (§7)
so a skill the JD repeats counts more."""
from app.scoring.taxonomy import Taxonomy
from app.scoring.extract import extract_terms

TAXO = Taxonomy({
    "kafka": {"aliases": ["apache kafka"], "type": "hard"},
    "kubernetes": {"aliases": ["k8s"], "type": "hard"},
    "communication": {"aliases": [], "type": "soft"},
})


def test_counts_single_term():
    counts = extract_terms("We run Kubernetes in prod.", TAXO)
    assert counts["kubernetes"] == 1


def test_counts_frequency():
    counts = extract_terms("Kafka here. Kafka there. More kafka.", TAXO)
    assert counts["kafka"] == 3


def test_alias_counts_under_canonical():
    counts = extract_terms("We use Apache Kafka and k8s.", TAXO)
    assert counts["kafka"] == 1
    assert counts["kubernetes"] == 1


def test_word_boundary_no_substring_false_positive():
    # 'kafkaesque' must not count as 'kafka'
    counts = extract_terms("A kafkaesque process.", TAXO)
    assert "kafka" not in counts


def test_absent_term_not_in_result():
    counts = extract_terms("Just communication skills.", TAXO)
    assert "kafka" not in counts
    assert counts["communication"] == 1
