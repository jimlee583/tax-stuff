import { useEffect, useMemo, useState } from "react";
import type { CSSProperties } from "react";

import {
  FILING_STATUS_LABELS,
  type FilingStatus,
  type GrossUpRequest,
} from "../types/grossup";
import PerYearTable, { type LookbackRow } from "./PerYearTable";

interface Props {
  onCalculate: (req: GrossUpRequest) => void;
  loading: boolean;
  minYear: number;
  maxYear: number;
}

const FILING_STATUSES: FilingStatus[] = ["single", "mfj", "mfs", "hoh"];

export default function InputPanel({
  onCalculate,
  loading,
  minYear,
  maxYear,
}: Props) {
  const [lumpSum, setLumpSum] = useState<number>(100_000);
  const [currentYear, setCurrentYear] = useState<number>(maxYear);
  const [currentAgi, setCurrentAgi] = useState<number>(100_000);
  const [currentStatus, setCurrentStatus] = useState<FilingStatus>("single");

  const [n, setN] = useState<number>(5);
  const [lookbackStatus, setLookbackStatus] =
    useState<FilingStatus>("single");
  const [rows, setRows] = useState<LookbackRow[]>(() =>
    initialRows(5, maxYear, 100_000),
  );

  const [validationError, setValidationError] = useState<string | null>(null);

  // Sync row count when N changes (preserve user-entered AGIs / years where possible).
  useEffect(() => {
    setRows((prev) => resizeRows(prev, n, currentYear));
  }, [n]);

  // When currentYear changes, push lookback years that are >= currentYear back into the valid range.
  useEffect(() => {
    setRows((prev) =>
      prev.map((r, idx) =>
        r.year >= currentYear
          ? { ...r, year: Math.max(minYear, currentYear - 1 - (prev.length - 1 - idx)) }
          : r,
      ),
    );
  }, [currentYear, minYear]);

  const perYearShare = useMemo(
    () => (n > 0 ? lumpSum / n : 0),
    [lumpSum, n],
  );

  const handleSubmit = () => {
    setValidationError(null);
    if (lumpSum <= 0) {
      setValidationError("Lump sum must be greater than 0.");
      return;
    }
    if (n < 1) {
      setValidationError("Need at least 1 lookback year.");
      return;
    }
    if (rows.length !== n) {
      setValidationError("Lookback row count mismatch.");
      return;
    }
    const years = rows.map((r) => r.year);
    if (new Set(years).size !== years.length) {
      setValidationError("Lookback years must be unique.");
      return;
    }
    if (years.some((y) => y >= currentYear)) {
      setValidationError(
        `All lookback years must be strictly before the award year (${currentYear}).`,
      );
      return;
    }
    if (rows.some((r) => r.agi < 0)) {
      setValidationError("AGIs must be non-negative.");
      return;
    }

    onCalculate({
      lump_sum_usd: lumpSum,
      lookback_years: years,
      lookback_agis: rows.map((r) => r.agi),
      lookback_filing_status: lookbackStatus,
      current_year: currentYear,
      current_agi: currentAgi,
      current_filing_status: currentStatus,
    });
  };

  const yearOptions: number[] = [];
  for (let y = minYear + 1; y <= maxYear; y++) yearOptions.push(y);

  return (
    <div style={styles.panel}>
      <h2 style={styles.heading}>Inputs</h2>

      <Section title="Lump-sum settlement">
        <Field label="Basic lump sum (USD)">
          <input
            type="number"
            min={0}
            step={1000}
            value={lumpSum}
            onChange={(e) => setLumpSum(parseFloat(e.target.value) || 0)}
            style={styles.input}
          />
        </Field>
      </Section>

      <Section title="Award (current) year">
        <Field label="Award year">
          <select
            value={currentYear}
            onChange={(e) => setCurrentYear(parseInt(e.target.value, 10))}
            style={styles.input}
          >
            {yearOptions.map((y) => (
              <option key={y} value={y}>
                {y}
              </option>
            ))}
          </select>
        </Field>
        <Field label="Award-year AGI (USD)">
          <input
            type="number"
            min={0}
            step={1000}
            value={currentAgi}
            onChange={(e) => setCurrentAgi(parseFloat(e.target.value) || 0)}
            style={styles.input}
          />
        </Field>
        <Field label="Award-year filing status">
          <FilingStatusRadio
            name="current-status"
            value={currentStatus}
            onChange={setCurrentStatus}
          />
        </Field>
      </Section>

      <Section title="Lost-wage (lookback) years">
        <Field label="Number of lookback years (N)">
          <input
            type="number"
            min={1}
            max={maxYear - minYear}
            step={1}
            value={n}
            onChange={(e) =>
              setN(Math.max(1, Math.min(maxYear - minYear, parseInt(e.target.value, 10) || 1)))
            }
            style={styles.input}
          />
        </Field>
        <Field label="Lookback filing status (applied to all rows)">
          <FilingStatusRadio
            name="lookback-status"
            value={lookbackStatus}
            onChange={setLookbackStatus}
          />
        </Field>
        <div style={styles.tableWrap}>
          <PerYearTable
            rows={rows}
            onChange={setRows}
            minYear={minYear}
            maxYear={currentYear - 1}
            perYearShare={perYearShare}
          />
        </div>
      </Section>

      {validationError && (
        <div style={styles.validation}>{validationError}</div>
      )}

      <button
        type="button"
        style={loading ? styles.buttonDisabled : styles.button}
        disabled={loading}
        onClick={handleSubmit}
      >
        {loading ? "Calculating…" : "Calculate Gross-Up"}
      </button>
    </div>
  );
}

function FilingStatusRadio({
  name,
  value,
  onChange,
}: {
  name: string;
  value: FilingStatus;
  onChange: (v: FilingStatus) => void;
}) {
  return (
    <div style={styles.radioGroup}>
      {FILING_STATUSES.map((s) => (
        <label key={s} style={styles.radioLabel}>
          <input
            type="radio"
            name={name}
            value={s}
            checked={value === s}
            onChange={() => onChange(s)}
          />
          <span style={styles.radioText}>{FILING_STATUS_LABELS[s]}</span>
        </label>
      ))}
    </div>
  );
}

function Section({
  title,
  children,
}: {
  title: string;
  children: React.ReactNode;
}) {
  return (
    <div style={styles.section}>
      <h3 style={styles.sectionHeading}>{title}</h3>
      {children}
    </div>
  );
}

function Field({
  label,
  children,
}: {
  label: string;
  children: React.ReactNode;
}) {
  return (
    <div style={styles.field}>
      <label style={styles.fieldLabel}>{label}</label>
      {children}
    </div>
  );
}

function initialRows(
  count: number,
  awardYear: number,
  defaultAgi: number,
): LookbackRow[] {
  const rows: LookbackRow[] = [];
  for (let i = 0; i < count; i++) {
    const year = awardYear - count + i;
    rows.push({ year, agi: defaultAgi });
  }
  return rows;
}

function resizeRows(
  prev: LookbackRow[],
  newCount: number,
  awardYear: number,
): LookbackRow[] {
  if (prev.length === newCount) return prev;
  if (newCount < prev.length) {
    return prev.slice(0, newCount);
  }
  // Append rows that don't collide with existing years.
  const taken = new Set(prev.map((r) => r.year));
  const out = [...prev];
  let candidate = awardYear - 1;
  while (out.length < newCount) {
    while (taken.has(candidate) && candidate > 1900) candidate--;
    out.push({ year: candidate, agi: 100_000 });
    taken.add(candidate);
    candidate--;
  }
  out.sort((a, b) => a.year - b.year);
  return out;
}

const styles: Record<string, CSSProperties> = {
  panel: {
    background: "#fff",
    borderRadius: "8px",
    padding: "1rem",
    boxShadow: "0 1px 3px rgba(0,0,0,0.06)",
    display: "flex",
    flexDirection: "column",
    gap: "0.85rem",
  },
  heading: {
    margin: 0,
    fontSize: "1rem",
    color: "#212529",
  },
  section: {
    display: "flex",
    flexDirection: "column",
    gap: "0.5rem",
    paddingTop: "0.5rem",
    borderTop: "1px solid #e9ecef",
  },
  sectionHeading: {
    margin: 0,
    fontSize: "0.78rem",
    textTransform: "uppercase",
    letterSpacing: "0.04em",
    color: "#868e96",
    fontWeight: 700,
  },
  field: {
    display: "flex",
    flexDirection: "column",
    gap: "0.2rem",
  },
  fieldLabel: {
    fontSize: "0.78rem",
    color: "#495057",
    fontWeight: 500,
  },
  input: {
    padding: "0.35rem 0.5rem",
    border: "1px solid #ced4da",
    borderRadius: "4px",
    fontSize: "0.9rem",
    background: "#fff",
  },
  radioGroup: {
    display: "flex",
    flexDirection: "column",
    gap: "0.15rem",
  },
  radioLabel: {
    display: "flex",
    alignItems: "center",
    gap: "0.4rem",
    fontSize: "0.85rem",
    color: "#212529",
    cursor: "pointer",
  },
  radioText: {
    userSelect: "none",
  },
  tableWrap: {
    marginTop: "0.25rem",
  },
  validation: {
    padding: "0.5rem 0.75rem",
    background: "#fff3cd",
    border: "1px solid #ffe69c",
    color: "#664d03",
    borderRadius: "4px",
    fontSize: "0.8rem",
  },
  button: {
    padding: "0.55rem 1rem",
    background: "#0d6efd",
    color: "#fff",
    border: "none",
    borderRadius: "6px",
    fontSize: "0.95rem",
    fontWeight: 600,
    cursor: "pointer",
    marginTop: "0.5rem",
  },
  buttonDisabled: {
    padding: "0.55rem 1rem",
    background: "#adb5bd",
    color: "#fff",
    border: "none",
    borderRadius: "6px",
    fontSize: "0.95rem",
    fontWeight: 600,
    cursor: "not-allowed",
    marginTop: "0.5rem",
  },
};
