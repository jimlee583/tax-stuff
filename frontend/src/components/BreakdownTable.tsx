import type { CSSProperties } from "react";
import type { GrossUpResponse, YearBreakdown } from "../types/grossup";

interface Props {
  data: GrossUpResponse;
}

export default function BreakdownTable({ data }: Props) {
  const rows: { row: YearBreakdown; tag: string }[] = [
    ...data.lookback_breakdown.map((row, i) => ({
      row,
      tag: `Past year ${i + 1}`,
    })),
    {
      row: data.current_breakdown_simple,
      tag: "Current (simple lump sum L)",
    },
    {
      row: data.current_breakdown_grossup,
      tag: "Current (grossed-up L_aug)",
    },
  ];

  return (
    <div style={styles.wrap}>
      <h3 style={styles.heading}>Per-year tax breakdown</h3>
      <div style={styles.scroll}>
        <table style={styles.table}>
          <thead>
            <tr>
              <th style={styles.th}>Scope</th>
              <th style={styles.th}>Year</th>
              <th style={styles.th}>Status</th>
              <th style={styles.thNum}>AGI</th>
              <th style={styles.thNum}>+ Income</th>
              <th style={styles.thNum}>Std. Ded.</th>
              <th style={styles.thNum}>Taxable (base / aug)</th>
              <th style={styles.thNum}>Tax (base / aug)</th>
              <th style={styles.thNum}>Extra Tax</th>
              <th style={styles.thNum}>Top Rate</th>
            </tr>
          </thead>
          <tbody>
            {rows.map(({ row, tag }, i) => {
              const isCurrent = i >= data.lookback_breakdown.length;
              const isGrossup = i === rows.length - 1;
              return (
                <tr
                  key={i}
                  style={
                    isGrossup
                      ? styles.trGrossup
                      : isCurrent
                        ? styles.trCurrent
                        : undefined
                  }
                >
                  <td style={styles.td}>{tag}</td>
                  <td style={styles.td}>{row.year}</td>
                  <td style={styles.td}>{row.filing_status.toUpperCase()}</td>
                  <td style={styles.tdNum}>{fmtUsd(row.agi)}</td>
                  <td style={styles.tdNum}>{fmtUsd(row.added_income)}</td>
                  <td style={styles.tdNum}>{fmtUsd(row.standard_deduction)}</td>
                  <td style={styles.tdNum}>
                    {fmtUsd(row.baseline_taxable_income)} /{" "}
                    {fmtUsd(row.augmented_taxable_income)}
                  </td>
                  <td style={styles.tdNum}>
                    {fmtUsd(row.baseline_tax)} / {fmtUsd(row.augmented_tax)}
                  </td>
                  <td style={styles.tdNumStrong}>{fmtUsd(row.extra_tax)}</td>
                  <td style={styles.tdNum}>
                    {(row.top_marginal_rate * 100).toFixed(0)}%
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <p style={styles.footnote}>
        Federal income tax only. AGI − standard deduction = taxable income;
        bracket rates from IRS Rev. Procs.
      </p>
    </div>
  );
}

function fmtUsd(n: number): string {
  return n.toLocaleString(undefined, {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: 0,
  });
}

const styles: Record<string, CSSProperties> = {
  wrap: {
    background: "#fff",
    borderRadius: "8px",
    padding: "1rem",
    boxShadow: "0 1px 3px rgba(0,0,0,0.06)",
  },
  heading: {
    margin: "0 0 0.75rem 0",
    fontSize: "1rem",
    color: "#212529",
  },
  scroll: {
    overflowX: "auto",
  },
  table: {
    width: "100%",
    borderCollapse: "collapse",
    fontSize: "0.82rem",
    fontVariantNumeric: "tabular-nums",
  },
  th: {
    textAlign: "left",
    padding: "0.4rem 0.5rem",
    borderBottom: "2px solid #dee2e6",
    color: "#495057",
    fontWeight: 600,
    whiteSpace: "nowrap",
  },
  thNum: {
    textAlign: "right",
    padding: "0.4rem 0.5rem",
    borderBottom: "2px solid #dee2e6",
    color: "#495057",
    fontWeight: 600,
    whiteSpace: "nowrap",
  },
  td: {
    padding: "0.35rem 0.5rem",
    borderBottom: "1px solid #f1f3f5",
    whiteSpace: "nowrap",
  },
  tdNum: {
    padding: "0.35rem 0.5rem",
    borderBottom: "1px solid #f1f3f5",
    textAlign: "right",
    whiteSpace: "nowrap",
  },
  tdNumStrong: {
    padding: "0.35rem 0.5rem",
    borderBottom: "1px solid #f1f3f5",
    textAlign: "right",
    fontWeight: 600,
    whiteSpace: "nowrap",
    color: "#a61e4d",
  },
  trCurrent: {
    background: "#f8f9fa",
  },
  trGrossup: {
    background: "#e7f5ff",
  },
  footnote: {
    margin: "0.75rem 0 0 0",
    fontSize: "0.75rem",
    color: "#868e96",
  },
};
