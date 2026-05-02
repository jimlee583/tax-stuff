import type { CSSProperties } from "react";
import type { GrossUpResponse } from "../types/grossup";
import BreakdownTable from "./BreakdownTable";

interface Props {
  data: GrossUpResponse;
}

export default function ResultPanel({ data }: Props) {
  const recommended = data.recommended_grossed_up_lump_sum_usd;
  const extraAdd = data.extra_to_add_grossup_usd;

  return (
    <div style={styles.wrap}>
      <div style={styles.cardRow}>
        <Card
          title="Extra federal tax owed THIS year on a lump-sum payout"
          subtitle={`If the recipient received the full $${fmtPlain(data.lump_sum_usd)} lump sum in ${data.current_breakdown_simple.year}.`}
          value={fmtUsd(data.extra_tax_current_simple_usd)}
        />
        <Card
          title="Extra federal tax that WOULD HAVE been owed across past years"
          subtitle={`If the wages had been paid as $${fmtPlain(data.per_year_share_usd)} per year across ${data.lookback_year_count} years.`}
          value={fmtUsd(data.t_past_total_usd)}
        />
        <Card
          title="Simple difference (extra to add to L)"
          subtitle="Award this much extra to cover only the raw tax delta. Note: this extra payout is itself taxed, so the recipient is NOT made whole."
          value={fmtUsd(data.extra_award_simple_usd)}
        />
      </div>

      <div style={styles.headlineCard}>
        <div style={styles.headlineLabel}>
          Recommended settlement payout (true gross-up)
        </div>
        <div style={styles.headlineValue}>{fmtUsd(recommended)}</div>
        <div style={styles.headlineSub}>
          Extra to add on top of the basic ${fmtPlain(data.lump_sum_usd)} lump
          sum: <strong>{fmtUsd(extraAdd)}</strong>
        </div>
        <div style={styles.headlineExplain}>
          After paying federal tax in {data.current_breakdown_grossup.year}, the
          recipient nets the same amount as if the wages had been paid out
          across the original {data.lookback_year_count} lookback years.
          Solver converged in {data.grossup_iterations} iterations (residual{" "}
          {Math.abs(data.grossup_residual_usd).toFixed(4)} USD).
        </div>
      </div>

      <BreakdownTable data={data} />
    </div>
  );
}

function Card({
  title,
  subtitle,
  value,
}: {
  title: string;
  subtitle: string;
  value: string;
}) {
  return (
    <div style={styles.card}>
      <div style={styles.cardTitle}>{title}</div>
      <div style={styles.cardValue}>{value}</div>
      <div style={styles.cardSubtitle}>{subtitle}</div>
    </div>
  );
}

function fmtUsd(n: number): string {
  return n.toLocaleString(undefined, {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: 2,
  });
}

function fmtPlain(n: number): string {
  return n.toLocaleString(undefined, {
    maximumFractionDigits: 0,
  });
}

const styles: Record<string, CSSProperties> = {
  wrap: {
    display: "flex",
    flexDirection: "column",
    gap: "1rem",
  },
  cardRow: {
    display: "grid",
    gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))",
    gap: "0.75rem",
  },
  card: {
    background: "#fff",
    borderRadius: "8px",
    padding: "0.85rem 1rem",
    boxShadow: "0 1px 3px rgba(0,0,0,0.06)",
    display: "flex",
    flexDirection: "column",
    gap: "0.4rem",
  },
  cardTitle: {
    fontSize: "0.78rem",
    fontWeight: 600,
    color: "#495057",
    textTransform: "uppercase",
    letterSpacing: "0.03em",
  },
  cardValue: {
    fontSize: "1.4rem",
    fontWeight: 700,
    color: "#212529",
    fontVariantNumeric: "tabular-nums",
  },
  cardSubtitle: {
    fontSize: "0.78rem",
    color: "#6c757d",
    lineHeight: 1.35,
  },
  headlineCard: {
    background: "linear-gradient(135deg, #0d6efd 0%, #0a58ca 100%)",
    color: "#fff",
    borderRadius: "10px",
    padding: "1.25rem 1.5rem",
    boxShadow: "0 2px 6px rgba(13, 110, 253, 0.3)",
    display: "flex",
    flexDirection: "column",
    gap: "0.4rem",
  },
  headlineLabel: {
    fontSize: "0.85rem",
    fontWeight: 600,
    textTransform: "uppercase",
    letterSpacing: "0.04em",
    opacity: 0.9,
  },
  headlineValue: {
    fontSize: "2.2rem",
    fontWeight: 700,
    fontVariantNumeric: "tabular-nums",
  },
  headlineSub: {
    fontSize: "0.95rem",
    opacity: 0.95,
  },
  headlineExplain: {
    fontSize: "0.78rem",
    opacity: 0.8,
    lineHeight: 1.4,
    paddingTop: "0.25rem",
    borderTop: "1px solid rgba(255,255,255,0.25)",
    marginTop: "0.25rem",
  },
};
