"""Term weighting (spec §7):
    weight_t = type_factor(t) * (1 + log2(jd_frequency_t))
    type_factor: hard_skill=3, soft_skill=1, other=1.5
A skill the JD mentions 3x counts more, without one repeated word dominating."""
import math

import pytest

from app.scoring.weight import term_weight


def test_hard_skill_frequency_one():
    assert term_weight("hard", 1) == pytest.approx(3.0)


def test_hard_skill_frequency_two_doubles_via_log():
    # 3 * (1 + log2(2)) = 3 * 2 = 6
    assert term_weight("hard", 2) == pytest.approx(6.0)


def test_hard_skill_frequency_four():
    # 3 * (1 + log2(4)) = 3 * 3 = 9
    assert term_weight("hard", 4) == pytest.approx(9.0)


def test_soft_skill_factor_is_one():
    assert term_weight("soft", 1) == pytest.approx(1.0)


def test_other_factor_is_one_point_five():
    assert term_weight("other", 1) == pytest.approx(1.5)


def test_frequency_uses_log2():
    assert term_weight("soft", 3) == pytest.approx(1 + math.log2(3))
