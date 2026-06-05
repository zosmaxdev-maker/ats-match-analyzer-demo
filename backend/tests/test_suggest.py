"""M6 (stretch) suggest mode (spec §8). Proposes HONEST bullet *scaffolds* with
placeholders for a missing-but-true skill — never fabricates specifics. The
anti-fabrication guarantee: every suggestion contains a [placeholder]."""
from app.scoring.suggest import suggest_phrasings


def test_returns_multiple_suggestions():
    out = suggest_phrasings("airflow", "hard")
    assert len(out) >= 2


def test_every_suggestion_mentions_the_term():
    out = suggest_phrasings("airflow", "hard")
    assert all("airflow" in s.lower() for s in out)


def test_every_suggestion_has_a_placeholder_never_fabricates():
    # the core safety property: a scaffold, not an invented claim
    for s in suggest_phrasings("kafka", "hard"):
        assert "[" in s and "]" in s


def test_multiword_term_titlecased():
    out = suggest_phrasings("data pipeline", "hard")
    assert any("Data Pipeline" in s for s in out)


def test_soft_skill_uses_behavioral_framing():
    out = suggest_phrasings("communication", "soft")
    assert all("[" in s for s in out)
    assert len(out) >= 2
