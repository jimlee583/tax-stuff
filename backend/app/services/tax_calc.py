"""Federal income tax bracket evaluator.

Pure functions that operate on the bracket schedules defined in
``app.services.tax_data``. All amounts are in US dollars.
"""

from __future__ import annotations

import math

from app.services.tax_data import (
    BracketSchedule,
    FilingStatus,
    brackets,
    standard_deduction,
)


def federal_income_tax(
    taxable_income: float, schedule: BracketSchedule
) -> float:
    """Apply a marginal-rate bracket schedule to a taxable-income amount.

    Brackets are ``(lower_threshold_usd, marginal_rate)`` tuples sorted by
    threshold ascending. The first bracket starts at zero. The final
    bracket has no upper bound; it applies to all income at or above its
    threshold.

    Returns the total tax liability (>= 0). Negative or zero taxable
    income produces zero tax.
    """
    if not math.isfinite(taxable_income):
        raise ValueError(f"taxable_income must be finite, got {taxable_income}")
    if taxable_income <= 0.0:
        return 0.0

    tax = 0.0
    for i, (lo, rate) in enumerate(schedule):
        hi = schedule[i + 1][0] if i + 1 < len(schedule) else math.inf
        if taxable_income <= lo:
            break
        slice_top = min(taxable_income, hi)
        tax += (slice_top - lo) * rate
    return tax


def taxable_income_from_agi(
    agi: float, year: int, status: FilingStatus
) -> float:
    """Apply the year+status standard deduction to AGI."""
    return max(0.0, agi - standard_deduction(year, status))


def tax_for_agi(agi: float, year: int, status: FilingStatus) -> float:
    """Convenience wrapper: AGI -> taxable income -> federal income tax."""
    return federal_income_tax(
        taxable_income_from_agi(agi, year, status),
        brackets(year, status),
    )


def top_marginal_rate_for_taxable_income(
    taxable_income: float, schedule: BracketSchedule
) -> float:
    """Return the marginal rate that applies to the next dollar earned."""
    if taxable_income <= 0.0:
        return schedule[0][1]
    rate = schedule[0][1]
    for lo, r in schedule:
        if taxable_income > lo:
            rate = r
        else:
            break
    return rate
