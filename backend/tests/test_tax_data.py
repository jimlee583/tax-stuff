"""Spot-check landmark values from the bracket and standard-deduction tables."""

import pytest

from app.services.tax_data import (
    ALL_STATUSES,
    BRACKETS,
    MAX_YEAR,
    MIN_YEAR,
    STANDARD_DEDUCTION,
    brackets,
    standard_deduction,
    supported_years,
)


def test_year_coverage_is_continuous():
    years = supported_years()
    assert years == list(range(MIN_YEAR, MAX_YEAR + 1))


def test_every_year_has_every_status():
    for year in supported_years():
        for status in ALL_STATUSES:
            assert status in STANDARD_DEDUCTION[year]
            assert status in BRACKETS[year]


def test_every_bracket_starts_at_zero():
    for year in supported_years():
        for status in ALL_STATUSES:
            sched = BRACKETS[year][status]
            assert sched[0][0] == 0.0
            assert sched[0][1] == 0.10


def test_brackets_are_sorted_with_monotone_thresholds():
    for year in supported_years():
        for status in ALL_STATUSES:
            sched = BRACKETS[year][status]
            thresholds = [t for t, _ in sched]
            assert thresholds == sorted(thresholds)
            assert len(set(thresholds)) == len(thresholds)


def test_marginal_rates_are_strictly_increasing():
    for year in supported_years():
        for status in ALL_STATUSES:
            rates = [r for _, r in BRACKETS[year][status]]
            for prev, curr in zip(rates, rates[1:]):
                assert curr > prev, (year, status, rates)


# ---------------------------------------------------------------------------
# Landmark spot checks against published IRS Rev. Procs.
# ---------------------------------------------------------------------------


def test_2010_single_bracket_landmarks():
    sched = brackets(2010, "single")
    assert sched[0] == (0.0, 0.10)
    assert sched[1][0] == 8_375.0
    assert sched[-1][1] == 0.35


def test_2017_mfj_standard_deduction():
    assert standard_deduction(2017, "mfj") == 12_700.0


def test_2018_tcja_standard_deduction_jump():
    assert standard_deduction(2018, "single") == 12_000.0
    assert standard_deduction(2018, "mfj") == 24_000.0
    assert standard_deduction(2018, "hoh") == 18_000.0


def test_2018_tcja_top_rate_is_37_pct():
    for status in ALL_STATUSES:
        assert brackets(2018, status)[-1][1] == 0.37


def test_2024_single_top_bracket():
    sched = brackets(2024, "single")
    assert sched[-1] == (609_350.0, 0.37)


def test_2024_mfj_top_bracket():
    sched = brackets(2024, "mfj")
    assert sched[-1] == (731_200.0, 0.37)


def test_2013_introduces_396_top_rate():
    for status in ALL_STATUSES:
        assert brackets(2013, status)[-1][1] == pytest.approx(0.396)


def test_2026_single_brackets_match_rev_proc_2025_32():
    sched = brackets(2026, "single")
    assert sched == [
        (0.0,        0.10),
        (12_400.0,   0.12),
        (50_400.0,   0.22),
        (105_700.0,  0.24),
        (201_775.0,  0.32),
        (256_225.0,  0.35),
        (640_600.0,  0.37),
    ]


def test_lookup_helpers_raise_on_unknown_year():
    with pytest.raises(ValueError):
        standard_deduction(1999, "single")
    with pytest.raises(ValueError):
        brackets(2050, "single")


def test_lookup_helpers_raise_on_unknown_status():
    with pytest.raises(ValueError):
        standard_deduction(2024, "qss")  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        brackets(2024, "")  # type: ignore[arg-type]
