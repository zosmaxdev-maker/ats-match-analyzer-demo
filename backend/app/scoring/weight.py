"""Term weighting (spec §7)."""
import math

_TYPE_FACTOR = {"hard": 3.0, "soft": 1.0, "other": 1.5}


def term_weight(term_type: str, jd_frequency: int) -> float:
    """weight = type_factor * (1 + log2(frequency))."""
    factor = _TYPE_FACTOR.get(term_type, _TYPE_FACTOR["other"])
    return factor * (1 + math.log2(jd_frequency))
