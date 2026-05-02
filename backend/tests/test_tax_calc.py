"""Hand-computed unit tests for the federal income tax bracket evaluator."""

import math

import pytest

from app.services.tax_calc import (
    federal_income_tax,
    tax_for_agi,
    taxable_income_from_agi,
    top_marginal_rate_for_taxable_income,
)
from app.services.tax_data import brackets


def _ti(year, status, taxable):
    """Compute tax directly from a taxable-income figure (skip AGI/std ded)."""
    return federal_income_tax(taxable, brackets(year, status))


def test_zero_and_negative_income_produce_zero_tax():
    assert _ti(2024, "single", 0.0) == 0.0
    assert _ti(2024, "single", -100.0) == 0.0


def test_income_at_first_bracket_top_pays_only_10_pct():
    # 2024 single: 10% bracket runs 0 → 11,600
    assert _ti(2024, "single", 11_600.0) == pytest.approx(1_160.0)


def test_income_one_dollar_above_first_bracket_uses_second_rate():
    # 2024 single: $11,601 → $1,160 + 0.12 = $1,160.12
    assert _ti(2024, "single", 11_601.0) == pytest.approx(1_160.12)


def test_2024_single_50k_taxable_income():
    # 0.10*11600 + 0.12*(47150-11600) + 0.22*(50000-47150)
    # = 1160 + 4266 + 627 = 6053
    assert _ti(2024, "single", 50_000.0) == pytest.approx(6_053.0)


def test_2024_mfj_100k_taxable_income():
    # 0.10*23200 + 0.12*(94300-23200) + 0.22*(100000-94300)
    # = 2320 + 8532 + 1254 = 12106
    assert _ti(2024, "mfj", 100_000.0) == pytest.approx(12_106.0)


def test_2017_single_50k_taxable_income_pre_tcja():
    # 0.10*9325 + 0.15*(37950-9325) + 0.25*(50000-37950)
    # = 932.50 + 4293.75 + 3012.50 = 8238.75
    assert _ti(2017, "single", 50_000.0) == pytest.approx(8_238.75)


def test_top_bracket_2024_single_1m():
    # Hand-computed sum across all 7 brackets:
    expected = (
        0.10 * 11_600.0
        + 0.12 * (47_150 - 11_600)
        + 0.22 * (100_525 - 47_150)
        + 0.24 * (191_950 - 100_525)
        + 0.32 * (243_725 - 191_950)
        + 0.35 * (609_350 - 243_725)
        + 0.37 * (1_000_000 - 609_350)
    )
    assert _ti(2024, "single", 1_000_000.0) == pytest.approx(expected)


def test_2013_uses_396_top_rate_for_high_earner_single():
    # Taxable income just above 400,000 (the 39.6% threshold for single 2013)
    extra = 10_000.0
    base = _ti(2013, "single", 400_000.0)
    top = _ti(2013, "single", 400_000.0 + extra)
    assert (top - base) == pytest.approx(0.396 * extra)


def test_taxable_income_from_agi_applies_std_deduction():
    # 2024 single std deduction = 14,600
    assert taxable_income_from_agi(50_000.0, 2024, "single") == 35_400.0
    # AGI < std deduction → zero
    assert taxable_income_from_agi(10_000.0, 2024, "single") == 0.0


def test_tax_for_agi_combines_std_ded_and_brackets():
    # 2024 single, AGI 50k:
    #   taxable = 50000 - 14600 = 35400
    #   tax = 0.10*11600 + 0.12*(35400-11600) = 1160 + 2856 = 4016
    assert tax_for_agi(50_000.0, 2024, "single") == pytest.approx(4_016.0)


def test_top_marginal_rate_lookup():
    sched = brackets(2024, "single")
    assert top_marginal_rate_for_taxable_income(0.0, sched) == 0.10
    assert top_marginal_rate_for_taxable_income(11_600.0, sched) == 0.10
    assert top_marginal_rate_for_taxable_income(11_600.01, sched) == 0.12
    assert top_marginal_rate_for_taxable_income(800_000.0, sched) == 0.37


def test_non_finite_inputs_rejected():
    sched = brackets(2024, "single")
    with pytest.raises(ValueError):
        federal_income_tax(math.inf, sched)
    with pytest.raises(ValueError):
        federal_income_tax(math.nan, sched)


def test_marginal_increment_within_a_single_bracket_uses_that_rate():
    # 2024 single: 22% bracket runs 47,150 → 100,525.
    # An additional $5,000 stacked entirely inside that bracket should
    # cost 22% × $5,000 = $1,100 of additional tax.
    base = _ti(2024, "single", 60_000.0)
    bumped = _ti(2024, "single", 65_000.0)
    assert (bumped - base) == pytest.approx(1_100.0)


def test_marginal_increment_spanning_a_bracket_boundary():
    # 2024 single: 12% bracket caps at 47,150; 22% bracket starts there.
    # Stack +$5,000 onto a $45,000 base. First $2,150 at 12% = $258;
    # next $2,850 at 22% = $627. Total extra = $885.
    base = _ti(2024, "single", 45_000.0)
    bumped = _ti(2024, "single", 50_000.0)
    assert (bumped - base) == pytest.approx(885.0)
