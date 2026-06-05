"""Skills taxonomy (spec §5): alias -> canonical resolution + type tagging."""
from __future__ import annotations

import json
from pathlib import Path

from app.scoring.normalize import normalize_term


class Taxonomy:
    def __init__(self, entries: dict):
        # entries: {canonical: {"aliases": [...], "type": "hard|soft|other"}}
        self._type: dict[str, str] = {}
        self._alias_to_canonical: dict[str, str] = {}
        for canonical, spec in entries.items():
            canon = normalize_term(canonical)
            self._type[canon] = spec.get("type", "other")
            self._alias_to_canonical[canon] = canon
            for alias in spec.get("aliases", []):
                self._alias_to_canonical[normalize_term(alias)] = canon

    @classmethod
    def from_file(cls, path: str | Path) -> "Taxonomy":
        return cls(json.loads(Path(path).read_text()))

    def resolve(self, term: str) -> str:
        """Map a raw term to its canonical form, or its normalized self."""
        norm = normalize_term(term)
        return self._alias_to_canonical.get(norm, norm)

    def type_of(self, term: str) -> str:
        """Type of a (canonical or raw) term; 'other' if unknown."""
        return self._type.get(self.resolve(term), "other")

    def surface_forms(self):
        """Yield (normalized_surface, canonical) for every alias and canonical.

        Longer surfaces first so multi-word terms get matched before their
        single-word parts when a caller wants greedy matching.
        """
        items = sorted(
            self._alias_to_canonical.items(),
            key=lambda kv: len(kv[0]),
            reverse=True,
        )
        yield from items


def default_taxonomy() -> Taxonomy:
    """Load the taxonomy JSON shipped next to this module."""
    return Taxonomy.from_file(Path(__file__).with_name("taxonomy.json"))
