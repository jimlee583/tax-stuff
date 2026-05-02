import type { CSSProperties } from "react";

export interface LookbackRow {
  year: number;
  agi: number;
}

interface Props {
  rows: LookbackRow[];
  onChange: (rows: LookbackRow[]) => void;
  minYear: number;
  maxYear: number;
  perYearShare: number;
}

export default function PerYearTable({
  rows,
  onChange,
  minYear,
  maxYear,
  perYearShare,
}: Props) {
  const yearOptions: number[] = [];
  for (let y = minYear; y <= maxYear; y++) yearOptions.push(y);

  const updateRow = (idx: number, patch: Partial<LookbackRow>) => {
    const next = rows.map((r, i) => (i === idx ? { ...r, ...patch } : r));
    onChange(next);
  };

  return (
    <table style={styles.table}>
      <colgroup>
        <col style={{ width: "1.75rem" }} />
        <col style={{ width: "5.25rem" }} />
        <col style={{ width: "6rem" }} />
        <col />
      </colgroup>
      <thead>
        <tr>
          <th style={styles.th}>#</th>
          <th style={styles.th}>Year</th>
          <th style={styles.th}>AGI ($)</th>
          <th style={styles.th}>+ Share ($)</th>
        </tr>
      </thead>
      <tbody>
        {rows.map((row, idx) => (
          <tr key={idx}>
            <td style={styles.tdIdx}>{idx + 1}</td>
            <td style={styles.td}>
              <select
                value={row.year}
                onChange={(e) =>
                  updateRow(idx, { year: parseInt(e.target.value, 10) })
                }
                style={styles.select}
              >
                {yearOptions.map((y) => (
                  <option key={y} value={y}>
                    {y}
                  </option>
                ))}
              </select>
            </td>
            <td style={styles.td}>
              <input
                type="number"
                min={0}
                step={100}
                value={Number.isFinite(row.agi) ? row.agi : 0}
                onChange={(e) =>
                  updateRow(idx, { agi: parseFloat(e.target.value) || 0 })
                }
                style={styles.input}
              />
            </td>
            <td style={styles.tdShare}>
              {perYearShare.toLocaleString(undefined, {
                style: "currency",
                currency: "USD",
                maximumFractionDigits: 0,
              })}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

const styles: Record<string, CSSProperties> = {
  table: {
    width: "100%",
    borderCollapse: "collapse",
    fontSize: "0.85rem",
    tableLayout: "fixed",
  },
  th: {
    textAlign: "left",
    padding: "0.25rem 0.4rem",
    borderBottom: "1px solid #ced4da",
    color: "#495057",
    fontWeight: 600,
  },
  td: {
    padding: "0.2rem 0.4rem",
    borderBottom: "1px solid #f1f3f5",
  },
  tdIdx: {
    padding: "0.2rem 0.4rem",
    borderBottom: "1px solid #f1f3f5",
    color: "#868e96",
    width: "1.5rem",
  },
  tdShare: {
    padding: "0.2rem 0.4rem",
    borderBottom: "1px solid #f1f3f5",
    color: "#495057",
    fontVariantNumeric: "tabular-nums",
  },
  select: {
    width: "100%",
    padding: "0.2rem 0.3rem",
    border: "1px solid #ced4da",
    borderRadius: "4px",
    fontSize: "0.85rem",
    background: "#fff",
  },
  input: {
    width: "100%",
    padding: "0.2rem 0.3rem",
    border: "1px solid #ced4da",
    borderRadius: "4px",
    fontSize: "0.85rem",
  },
};
