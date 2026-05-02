"""Lump-sum settlement gross-up solver.

Given:
- A "basic" lump sum L the recipient would have received as wages,
- N lookback years (each with the recipient's actual AGI), and
- The current/award year (with the recipient's actual AGI),
- A single filing status used for the lookback years and (possibly different)
  status for the current year,

compute:
1. The total additional federal income tax that *would have been* owed had
   the wages been paid in equal shares of L/N across the lookback years.
2. The additional federal income tax owed in the current year if the entire
   lump sum L is added on top of the recipient's current-year AGI.
3. The "simple delta" extra payout that exactly covers the difference in (2)
   minus (1) — note this payout is itself taxable, so the recipient is *not*
   made whole.
4. The "true gross-up" payout L_aug, solved iteratively, such that the
   recipient's after-tax cash from a lump sum of L_aug equals the after-tax
   cash they would have received in aggregate had the wages been paid out
   over the original years.

All amounts are in US dollars.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.services.tax_calc import (
    federal_income_tax,
    tax_for_agi,
    top_marginal_rate_for_taxable_income,
    taxable_income_from_agi,
)
from app.services.tax_data import FilingStatus, brackets, standard_deduction


# ---------------------------------------------------------------------------
# Per-year breakdown record
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class YearBreakdown:
    year: int
    filing_status: FilingStatus
    agi: float
    added_income: float          # share s = L/N for lookback rows; lump sum X for current
    standard_deduction: float
    baseline_taxable_income: float
    baseline_tax: float
    augmented_taxable_income: float
    augmented_tax: float
    extra_tax: float             # augmented_tax - baseline_tax
    top_marginal_rate: float     # rate that applies to the next dollar at augmented income


def _year_breakdown(
    year: int,
    status: FilingStatus,
    agi: float,
    added_income: float,
) -> YearBreakdown:
    """Compute baseline vs augmented tax for one (year, status, AGI) row."""
    sched = brackets(year, status)
    std = standard_deduction(year, status)
    base_ti = taxable_income_from_agi(agi, year, status)
    aug_ti = max(0.0, agi + added_income - std)
    base_tax = federal_income_tax(base_ti, sched)
    aug_tax = federal_income_tax(aug_ti, sched)
    return YearBreakdown(
        year=year,
        filing_status=status,
        agi=agi,
        added_income=added_income,
        standard_deduction=std,
        baseline_taxable_income=base_ti,
        baseline_tax=base_tax,
        augmented_taxable_income=aug_ti,
        augmented_tax=aug_tax,
        extra_tax=aug_tax - base_tax,
        top_marginal_rate=top_marginal_rate_for_taxable_income(aug_ti, sched),
    )


# ---------------------------------------------------------------------------
# Main solver
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class GrossUpResult:
    lump_sum: float
    per_year_share: float
    lookback_breakdown: list[YearBreakdown]
    t_past_total: float
    current_breakdown_simple: YearBreakdown        # extra tax assuming lump sum = L
    current_breakdown_grossup: YearBreakdown       # extra tax assuming lump sum = L_aug
    extra_tax_current_simple: float
    extra_award_simple: float
    recommended_grossed_up_lump_sum: float
    extra_to_add_grossup: float
    grossup_iterations: int
    grossup_residual_usd: float


def compute_grossup(
    *,
    lump_sum: float,
    lookback_years: list[int],
    lookback_agis: list[float],
    lookback_filing_status: FilingStatus,
    current_year: int,
    current_agi: float,
    current_filing_status: FilingStatus,
    convergence_tolerance_usd: float = 0.01,
    max_iterations: int = 200,
) -> GrossUpResult:
    """Run the full gross-up calculation and return all intermediates."""
    if lump_sum <= 0.0:
        raise ValueError("lump_sum must be positive")
    if len(lookback_years) != len(lookback_agis):
        raise ValueError(
            "lookback_years and lookback_agis must have the same length"
        )
    if not lookback_years:
        raise ValueError("at least one lookback year is required")

    n = len(lookback_years)
    share = lump_sum / n

    # ---- Past-year would-have-been extra tax (T_past) -----------------
    lookback_breakdown: list[YearBreakdown] = []
    for year, agi in zip(lookback_years, lookback_agis):
        lookback_breakdown.append(
            _year_breakdown(year, lookback_filing_status, agi, share)
        )
    t_past = sum(row.extra_tax for row in lookback_breakdown)

    # ---- Current-year extra tax as a function of the actual payout X --
    def current_extra_tax(x: float) -> float:
        return _year_breakdown(
            current_year, current_filing_status, current_agi, x
        ).extra_tax

    extra_tax_current_simple = current_extra_tax(lump_sum)
    extra_award_simple = extra_tax_current_simple - t_past

    # ---- True gross-up: solve f(X) = X - extra_tax_current(X) - (L - T_past) = 0
    target = lump_sum - t_past

    def f(x: float) -> float:
        return x - current_extra_tax(x) - target

    # f(L) = L - extra_tax_current(L) - (L - T_past) = T_past - extra_tax_current(L)
    #      = -extra_award_simple
    # If extra_award_simple <= 0, no gross-up is needed (the recipient is
    # already at least as well off receiving the lump sum as the spread).
    if extra_award_simple <= 0.0:
        l_aug = lump_sum
        iters = 0
        residual = f(l_aug)
    else:
        # Bisection. f is monotonic non-decreasing in X (marginal tax rate
        # < 1). Lower bound is L (where f = -extra_award_simple < 0). For an
        # upper bound, expand until f >= 0.
        lo = lump_sum
        hi = max(lump_sum * 2.0, lump_sum + extra_award_simple * 4.0 + 1_000.0)
        # Guarantee f(hi) > 0 by doubling hi until true (terminates quickly
        # because top marginal rate r_top < 1, so f(X) ~ (1 - r_top) X grows
        # without bound).
        bound_iters = 0
        while f(hi) < 0.0 and bound_iters < 60:
            hi *= 2.0
            bound_iters += 1
        if f(hi) < 0.0:
            raise RuntimeError(
                "Could not bracket the gross-up root; check inputs."
            )

        iters = 0
        residual = f(lo)
        while iters < max_iterations:
            mid = 0.5 * (lo + hi)
            f_mid = f(mid)
            if f_mid > 0.0:
                hi = mid
            else:
                lo = mid
            iters += 1
            if (hi - lo) <= convergence_tolerance_usd:
                break
            residual = f_mid
        l_aug = 0.5 * (lo + hi)
        residual = f(l_aug)

    extra_to_add = l_aug - lump_sum

    # ---- Final breakdown rows for the current year ---------------------
    current_breakdown_simple = _year_breakdown(
        current_year, current_filing_status, current_agi, lump_sum
    )
    current_breakdown_grossup = _year_breakdown(
        current_year, current_filing_status, current_agi, l_aug
    )

    return GrossUpResult(
        lump_sum=lump_sum,
        per_year_share=share,
        lookback_breakdown=lookback_breakdown,
        t_past_total=t_past,
        current_breakdown_simple=current_breakdown_simple,
        current_breakdown_grossup=current_breakdown_grossup,
        extra_tax_current_simple=extra_tax_current_simple,
        extra_award_simple=extra_award_simple,
        recommended_grossed_up_lump_sum=l_aug,
        extra_to_add_grossup=extra_to_add,
        grossup_iterations=iters,
        grossup_residual_usd=residual,
    )


__all__ = [
    "YearBreakdown",
    "GrossUpResult",
    "compute_grossup",
    "tax_for_agi",
]
