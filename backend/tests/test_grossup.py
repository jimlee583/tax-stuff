"""Tests for the lump-sum gross-up solver."""

import pytest

from app.services.grossup import compute_grossup
from app.services.tax_calc import tax_for_agi


def test_solver_residual_within_one_cent_for_user_example():
    # The user's stated example: $100k lump sum, 5 years × $20k AGI bumps,
    # single filing status throughout, current year 2026.
    res = compute_grossup(
        lump_sum=100_000.0,
        lookback_years=[2020, 2021, 2022, 2023, 2024],
        lookback_agis=[20_000.0, 20_000.0, 20_000.0, 20_000.0, 20_000.0],
        lookback_filing_status="single",
        current_year=2026,
        current_agi=20_000.0,
        current_filing_status="single",
    )
    assert res.per_year_share == pytest.approx(20_000.0)
    assert abs(res.grossup_residual_usd) <= 0.01
    # The augmented lump sum + current AGI is well above 100k AGI, which is
    # in the 22% federal bracket for 2026 single. The split shares stay in
    # the 12% bracket. A non-trivial gross-up is therefore expected.
    assert res.recommended_grossed_up_lump_sum > res.lump_sum
    assert res.extra_award_simple > 0.0


def test_after_tax_invariant_holds_at_grossed_up_amount():
    """After-tax cash from L_aug must equal (L - T_past) within tolerance."""
    res = compute_grossup(
        lump_sum=250_000.0,
        lookback_years=[2018, 2019, 2020, 2021, 2022, 2023, 2024],
        lookback_agis=[55_000.0, 60_000.0, 62_000.0, 65_000.0, 70_000.0,
                       72_000.0, 75_000.0],
        lookback_filing_status="mfj",
        current_year=2026,
        current_agi=80_000.0,
        current_filing_status="mfj",
    )
    after_tax_grossup = (
        res.recommended_grossed_up_lump_sum
        - res.current_breakdown_grossup.extra_tax
    )
    spread_after_tax = res.lump_sum - res.t_past_total
    assert after_tax_grossup == pytest.approx(spread_after_tax, abs=0.01)


def test_no_grossup_needed_when_current_marginal_rate_matches_past():
    """If past and current AGIs are identical, the marginal rates that apply
    to the share are the same in past years and (after stacking the share)
    in the current year, but the current year stacks N×share at once and so
    pushes into higher brackets. To produce a true zero gross-up we use a
    very small lump sum that stays inside the same bracket in both cases."""
    # Tiny lump sum entirely inside the 12% bracket for both the past and
    # current configurations. Share = 100/5 = 20.
    res = compute_grossup(
        lump_sum=100.0,
        lookback_years=[2024, 2024, 2024, 2024, 2024],  # same year is allowed
        lookback_agis=[40_000.0] * 5,
        lookback_filing_status="single",
        current_year=2024,
        current_agi=40_000.0,
        current_filing_status="single",
    )
    # Past extra tax = 5 × 0.12 × 20 = $12.0; current extra = 0.12 × 100 = $12.
    assert res.t_past_total == pytest.approx(12.0)
    assert res.extra_tax_current_simple == pytest.approx(12.0)
    assert res.extra_award_simple == pytest.approx(0.0, abs=1e-6)
    # No gross-up needed: recommended ≈ lump sum (within the solver's $0.01
    # convergence tolerance).
    assert res.recommended_grossed_up_lump_sum == pytest.approx(100.0, abs=0.01)
    assert res.extra_to_add_grossup == pytest.approx(0.0, abs=0.01)


def test_single_bracket_closed_form_grossup():
    """When both past extra tax and current extra tax fall entirely inside
    one bracket of rate r, the closed-form gross-up is

        L_aug = (L - T_past) / (1 - r)

    Construct a scenario where:
      - Each past-year share stays in the same single bracket as a current
        sized lump sum bump (i.e. all activity is in one rate band).
      - We can then check the closed-form against the solver.

    Use 2024 single brackets. The 24% bracket runs (taxable) 100,525 →
    191,950. With std deduction 14,600, that's AGI 115,125 → 206,550.
    Take baseline AGI = 130,000 (well inside the band) and a $50,000 lump
    sum split 5 ways for $10,000 each. Each $10k bump (past) keeps AGI at
    140,000 — still inside. The full $50k bump (current) takes AGI to
    180,000 — still inside. r = 0.24 throughout.
    """
    res = compute_grossup(
        lump_sum=50_000.0,
        lookback_years=[2024, 2024, 2024, 2024, 2024],
        lookback_agis=[130_000.0] * 5,
        lookback_filing_status="single",
        current_year=2024,
        current_agi=130_000.0,
        current_filing_status="single",
    )
    r = 0.24
    # Each year past extra = 0.24 * 10_000 = 2400. T_past = 5 * 2400 = 12,000.
    # Current extra (simple) = 0.24 * 50_000 = 12,000.
    # extra_award_simple = 0. Therefore L_aug = L (no gross-up needed).
    # Closed form yields the same: (L - T_past)/(1-r) = (50000-12000)/0.76 =
    # 50000 → matches.
    assert res.t_past_total == pytest.approx(12_000.0)
    assert res.extra_tax_current_simple == pytest.approx(12_000.0)
    assert res.recommended_grossed_up_lump_sum == pytest.approx(
        (res.lump_sum - res.t_past_total) / (1 - r), abs=0.01
    )


def test_single_bracket_closed_form_with_real_grossup():
    """Past AGIs are lower than current AGI so the past-year shares hit a
    lower bracket and the closed-form gross-up is non-trivial. Both sides'
    marginal activity must be confined to a single bracket for the closed
    form to apply.

    Use 2024 single. Past AGI = 30,000, share = $4,000 (lump sum 20k / 5);
    AGI+share = 34,000 → taxable 19,400, well inside the 12% bracket
    (11,600 → 47,150). Current AGI = 130,000 → taxable 115,400, just inside
    the 24% bracket (100,525 → 191,950). The grossed-up bump stays inside
    the 24% band as well.

    Past per-year share extra = 0.12 * 4000 = 480. T_past = 5 * 480 = 2,400.
    Current side: every dollar of lump sum (and gross-up) is taxed at 24%
    while the augmented taxable stays in (100,525, 191,950].

    Closed form: L_aug = (L - T_past) / (1 - 0.24) = 17,600 / 0.76 ≈
    23,157.8947.
    """
    res = compute_grossup(
        lump_sum=20_000.0,
        lookback_years=[2024, 2024, 2024, 2024, 2024],
        lookback_agis=[30_000.0] * 5,
        lookback_filing_status="single",
        current_year=2024,
        current_agi=130_000.0,
        current_filing_status="single",
    )
    assert res.t_past_total == pytest.approx(2_400.0)
    expected_l_aug = (res.lump_sum - res.t_past_total) / (1 - 0.24)
    assert res.recommended_grossed_up_lump_sum == pytest.approx(
        expected_l_aug, abs=0.01
    )
    assert abs(res.grossup_residual_usd) <= 0.01
    # And the gross-up actually keeps the augmented taxable income within
    # the 24% band.
    aug_taxable = 130_000.0 - 14_600.0 + res.recommended_grossed_up_lump_sum
    assert 100_525.0 < aug_taxable <= 191_950.0


def test_breakdown_sums_match_per_year_extras():
    res = compute_grossup(
        lump_sum=80_000.0,
        lookback_years=[2019, 2020, 2021, 2022],
        lookback_agis=[45_000.0, 47_000.0, 49_000.0, 51_000.0],
        lookback_filing_status="single",
        current_year=2025,
        current_agi=60_000.0,
        current_filing_status="single",
    )
    summed = sum(row.extra_tax for row in res.lookback_breakdown)
    assert summed == pytest.approx(res.t_past_total)
    # Per-year breakdown should compute baseline_tax matching tax_for_agi.
    for row in res.lookback_breakdown:
        assert row.baseline_tax == pytest.approx(
            tax_for_agi(row.agi, row.year, row.filing_status)
        )


def test_invalid_inputs():
    with pytest.raises(ValueError):
        compute_grossup(
            lump_sum=-1.0, lookback_years=[2024], lookback_agis=[10.0],
            lookback_filing_status="single", current_year=2025,
            current_agi=10.0, current_filing_status="single",
        )
    with pytest.raises(ValueError):
        compute_grossup(
            lump_sum=100.0, lookback_years=[], lookback_agis=[],
            lookback_filing_status="single", current_year=2025,
            current_agi=10.0, current_filing_status="single",
        )
    with pytest.raises(ValueError):
        compute_grossup(
            lump_sum=100.0, lookback_years=[2024], lookback_agis=[],
            lookback_filing_status="single", current_year=2025,
            current_agi=10.0, current_filing_status="single",
        )


def test_grossup_converges_quickly():
    res = compute_grossup(
        lump_sum=500_000.0,
        lookback_years=list(range(2010, 2025)),  # 15 years
        lookback_agis=[40_000.0 + 1_000.0 * i for i in range(15)],
        lookback_filing_status="hoh",
        current_year=2026,
        current_agi=90_000.0,
        current_filing_status="hoh",
    )
    assert res.grossup_iterations < 60
    assert abs(res.grossup_residual_usd) <= 0.01
