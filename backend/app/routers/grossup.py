"""Gross-up router — POST /api/grossup, GET /api/grossup/coverage."""

from __future__ import annotations

from dataclasses import asdict

from fastapi import APIRouter

from app.models import (
    CoverageResponse,
    GrossUpRequest,
    GrossUpResponse,
    YearBreakdownModel,
)
from app.services.grossup import YearBreakdown, compute_grossup
from app.services.tax_data import ALL_STATUSES, MAX_YEAR, MIN_YEAR

router = APIRouter(prefix="/api", tags=["grossup"])


def _row_to_model(row: YearBreakdown) -> YearBreakdownModel:
    return YearBreakdownModel(**asdict(row))


@router.post("/grossup", response_model=GrossUpResponse)
def post_grossup(req: GrossUpRequest) -> GrossUpResponse:
    """Run the lump-sum settlement gross-up calculation."""
    res = compute_grossup(
        lump_sum=req.lump_sum_usd,
        lookback_years=list(req.lookback_years),
        lookback_agis=list(req.lookback_agis),
        lookback_filing_status=req.lookback_filing_status,
        current_year=req.current_year,
        current_agi=req.current_agi,
        current_filing_status=req.current_filing_status,
    )
    return GrossUpResponse(
        lump_sum_usd=res.lump_sum,
        per_year_share_usd=res.per_year_share,
        lookback_year_count=len(res.lookback_breakdown),
        lookback_breakdown=[_row_to_model(r) for r in res.lookback_breakdown],
        t_past_total_usd=res.t_past_total,
        current_breakdown_simple=_row_to_model(res.current_breakdown_simple),
        current_breakdown_grossup=_row_to_model(res.current_breakdown_grossup),
        extra_tax_current_simple_usd=res.extra_tax_current_simple,
        extra_award_simple_usd=res.extra_award_simple,
        recommended_grossed_up_lump_sum_usd=res.recommended_grossed_up_lump_sum,
        extra_to_add_grossup_usd=res.extra_to_add_grossup,
        grossup_iterations=res.grossup_iterations,
        grossup_residual_usd=res.grossup_residual_usd,
    )


@router.get("/grossup/coverage", response_model=CoverageResponse)
def get_coverage() -> CoverageResponse:
    """Return the supported tax-year range and filing statuses."""
    return CoverageResponse(
        min_year=MIN_YEAR,
        max_year=MAX_YEAR,
        filing_statuses=list(ALL_STATUSES),
    )
