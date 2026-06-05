"""Normalization is the foundation of the scoring engine (spec §5, §7):
lowercase, hyphen->space, collapse whitespace, strip — so that
'Apache-Kafka', 'apache kafka', and 'APACHE  KAFKA' all align."""
from app.scoring.normalize import normalize_term


def test_lowercases():
    assert normalize_term("Kubernetes") == "kubernetes"


def test_hyphen_becomes_space():
    assert normalize_term("CI-CD") == "ci cd"


def test_collapses_and_strips_whitespace():
    assert normalize_term("  apache   kafka  ") == "apache kafka"


def test_combined():
    assert normalize_term("Apache-Kafka  Streams") == "apache kafka streams"
