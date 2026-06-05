"""The skills taxonomy (spec §5) maps aliases -> a canonical skill and
tags each canonical as hard / soft / other. It is how 'K8s' and
'Kubernetes' collapse to one term, and how weighting knows a term's type."""
from app.scoring.taxonomy import Taxonomy

TAXO = Taxonomy({
    "kubernetes": {"aliases": ["k8s", "kube"], "type": "hard"},
    "kafka": {"aliases": ["apache kafka"], "type": "hard"},
    "communication": {"aliases": [], "type": "soft"},
})


def test_canonical_resolves_to_itself():
    assert TAXO.resolve("kubernetes") == "kubernetes"


def test_alias_resolves_to_canonical():
    assert TAXO.resolve("k8s") == "kubernetes"
    assert TAXO.resolve("apache kafka") == "kafka"


def test_alias_resolution_is_normalized():
    # 'K8s' and 'Apache-Kafka' must resolve despite case / hyphens
    assert TAXO.resolve("K8s") == "kubernetes"
    assert TAXO.resolve("Apache-Kafka") == "kafka"


def test_unknown_term_resolves_to_normalized_self():
    assert TAXO.resolve("Golang") == "golang"


def test_type_of_known_term():
    assert TAXO.type_of("kubernetes") == "hard"
    assert TAXO.type_of("communication") == "soft"


def test_type_of_unknown_term_is_other():
    assert TAXO.type_of("golang") == "other"


def test_loads_from_json_file(tmp_path):
    import json
    p = tmp_path / "taxo.json"
    p.write_text(json.dumps({"rails": {"aliases": ["ror", "ruby on rails"], "type": "hard"}}))
    t = Taxonomy.from_file(p)
    assert t.resolve("RoR") == "rails"
    assert t.type_of("rails") == "hard"
