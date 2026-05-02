"""Pydantic request/response models for the gross-up endpoint."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, model_validator

from app.services.tax_data import MAX_YEAR, MIN_YEAR

FilingStatusModel = Literal["single", "mfj", "mfs", "hoh"]


class GrossUpRequest(BaseModel):
    """Inputs for the lump-sum settlement gross-up calculation."""

    lump_sum_usd: float = Field(
        ..., gt=0,
        description="The 'basic' settlement amount L the recipient would have "
                    "received as wages (e.g. 100000 for $100k).",
    )
    lookback_years: list[int] = Field(
        ..., min_length=1,
        description=f"Calendar years of the lost wages, each in "
                    f"[{MIN_YEAR}, {MAX_YEAR - 1}]. The lump sum is split "
                    "uniformly across these years.",
    )
    lookback_agis: list[float] = Field(
        ..., min_length=1,
        description="The recipient's actual AGI for each lookback year, in "
                    "the same order as lookback_years.",
    )
    lookback_filing_status: FilingStatusModel = Field(
        ...,
        description="Filing status used for all lookback years.",
    )
    current_year: int = Field(
        ..., ge=MIN_YEAR + 1, le=MAX_YEAR,
        description="Calendar year in which the lump sum is awarded.",
    )
    current_agi: float = Field(
        ..., ge=0,
        description="The recipient's AGI in the award year, BEFORE the lump "
                    "sum is added.",
    )
    current_filing_status: FilingStatusModel = Field(
        ...,
        description="Filing status for the award year.",
    )

    @model_validator(mode="after")
    def _validate(self) -> "GrossUpRequest":
        if len(self.lookback_years) != len(self.lookback_agis):
            raise ValueError(
                "lookback_years and lookback_agis must be the same length."
            )
        for y in self.lookback_years:
            if not (MIN_YEAR <= y <= MAX_YEAR - 1):
                raise ValueError(
                    f"lookback year {y} is outside the supported range "
                    f"[{MIN_YEAR}, {MAX_YEAR - 1}]."
                )
        if any(a < 0 for a in self.lookback_agis):
            raise ValueError("lookback AGIs must be non-negative.")
        max_lookback = max(self.lookback_years)
        if self.current_year <= max_lookback:
            raise ValueError(
                f"current_year ({self.current_year}) must be strictly after "
                f"the latest lookback year ({max_lookback})."
            )
        return self


class YearBreakdownModel(BaseModel):
    """Per-year baseline vs augmented tax record."""

    year: int
    filing_status: FilingStatusModel
    agi: float
    added_income: float
    standard_deduction: float
    baseline_taxable_income: float
    baseline_tax: float
    augmented_taxable_income: float
    augmented_tax: float
    extra_tax: float
    top_marginal_rate: float


class GrossUpResponse(BaseModel):
    """Result of a gross-up calculation."""

    # Echo of inputs for client-side display
    lump_sum_usd: float
    per_year_share_usd: float
    lookback_year_count: int

    # Past-side aggregate
    lookback_breakdown: list[YearBreakdownModel]
    t_past_total_usd: float

    # Current-year extra tax under the two scenarios
    current_breakdown_simple: YearBreakdownModel
    current_breakdown_grossup: YearBreakdownModel

    # Headline numbers
    extra_tax_current_simple_usd: float
    extra_award_simple_usd: float
    recommended_grossed_up_lump_sum_usd: float
    extra_to_add_grossup_usd: float

    # Solver diagnostics
    grossup_iterations: int
    grossup_residual_usd: float


class CoverageResponse(BaseModel):
    """Static metadata describing the supported tax-year/status coverage."""

    min_year: int
    max_year: int
    filing_statuses: list[FilingStatusModel]
