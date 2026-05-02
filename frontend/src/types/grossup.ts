export type FilingStatus = "single" | "mfj" | "mfs" | "hoh";

export interface GrossUpRequest {
  lump_sum_usd: number;
  lookback_years: number[];
  lookback_agis: number[];
  lookback_filing_status: FilingStatus;
  current_year: number;
  current_agi: number;
  current_filing_status: FilingStatus;
}

export interface YearBreakdown {
  year: number;
  filing_status: FilingStatus;
  agi: number;
  added_income: number;
  standard_deduction: number;
  baseline_taxable_income: number;
  baseline_tax: number;
  augmented_taxable_income: number;
  augmented_tax: number;
  extra_tax: number;
  top_marginal_rate: number;
}

export interface GrossUpResponse {
  lump_sum_usd: number;
  per_year_share_usd: number;
  lookback_year_count: number;
  lookback_breakdown: YearBreakdown[];
  t_past_total_usd: number;
  current_breakdown_simple: YearBreakdown;
  current_breakdown_grossup: YearBreakdown;
  extra_tax_current_simple_usd: number;
  extra_award_simple_usd: number;
  recommended_grossed_up_lump_sum_usd: number;
  extra_to_add_grossup_usd: number;
  grossup_iterations: number;
  grossup_residual_usd: number;
}

export interface CoverageResponse {
  min_year: number;
  max_year: number;
  filing_statuses: FilingStatus[];
}

export const FILING_STATUS_LABELS: Record<FilingStatus, string> = {
  single: "Single",
  mfj: "Married Filing Jointly",
  mfs: "Married Filing Separately",
  hoh: "Head of Household",
};
