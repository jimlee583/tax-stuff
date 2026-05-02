import { useEffect, useState } from "react";
import type { CSSProperties } from "react";

import { fetchCoverage, runGrossUp } from "./api/grossup";
import InputPanel from "./components/InputPanel";
import ResultPanel from "./components/ResultPanel";
import type {
  CoverageResponse,
  GrossUpRequest,
  GrossUpResponse,
} from "./types/grossup";

const FALLBACK_COVERAGE: CoverageResponse = {
  min_year: 2010,
  max_year: 2026,
  filing_statuses: ["single", "mfj", "mfs", "hoh"],
};

export default function App() {
  const [coverage, setCoverage] = useState<CoverageResponse | null>(null);
  const [coverageError, setCoverageError] = useState<string | null>(null);
  const [result, setResult] = useState<GrossUpResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchCoverage()
      .then(setCoverage)
      .catch((err) => {
        setCoverageError(
          err instanceof Error ? err.message : "Could not load year coverage.",
        );
        setCoverage(FALLBACK_COVERAGE);
      });
  }, []);

  async function handleCalculate(req: GrossUpRequest) {
    setLoading(true);
    setError(null);
    try {
      const data = await runGrossUp(req);
      setResult(data);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Unexpected error");
    } finally {
      setLoading(false);
    }
  }

  const cov = coverage ?? FALLBACK_COVERAGE;

  return (
    <div style={styles.app}>
      <header style={styles.header}>
        <h1 style={styles.title}>Settlement Lump-Sum Gross-Up Calculator</h1>
        <span style={styles.version}>
          v1.0 — US Federal income tax {cov.min_year}–{cov.max_year}
        </span>
      </header>

      <div style={styles.body}>
        <aside style={styles.sidebar}>
          <InputPanel
            onCalculate={handleCalculate}
            loading={loading}
            minYear={cov.min_year}
            maxYear={cov.max_year}
          />
          {coverageError && (
            <div style={styles.coverageWarn}>
              Could not contact backend for tax-year coverage; falling back to
              defaults. ({coverageError})
            </div>
          )}
        </aside>

        <main style={styles.main}>
          {error && <div style={styles.error}>{error}</div>}

          {!result && !error && (
            <div style={styles.placeholder}>
              <h2 style={styles.placeholderHeading}>
                What this tool computes
              </h2>
              <p style={styles.placeholderBody}>
                When a court awards a person a lump-sum settlement for wages
                lost over multiple past years, paying it all in one tax year
                pushes the recipient into higher federal tax brackets than they
                would have hit if the wages had been spread across the years
                they were earned.
              </p>
              <p style={styles.placeholderBody}>
                This calculator solves for the <strong>grossed-up payout
                amount</strong> such that, after the recipient pays the
                higher current-year federal income tax, they net the same
                amount they would have received if the wages had been paid
                across the original lookback years (taxed in each of those
                years).
              </p>
              <p style={styles.placeholderBody}>
                Enter the basic lump sum, the lookback years and AGIs, the
                award-year AGI, and filing statuses on the left, then click{" "}
                <strong>Calculate Gross-Up</strong>.
              </p>
            </div>
          )}

          {result && <ResultPanel data={result} />}
        </main>
      </div>

      <footer style={styles.footer}>
        Federal income tax only — does not include state tax, FICA/SECA, AMT,
        NIIT, QBI, credits, or itemized deductions. Bracket and standard-
        deduction values are sourced from published IRS Revenue Procedures
        and may need updating after subsequent legislation.
      </footer>
    </div>
  );
}

const styles: Record<string, CSSProperties> = {
  app: {
    minHeight: "100vh",
    background: "#e9ecef",
    fontFamily: "Inter, system-ui, -apple-system, sans-serif",
    display: "flex",
    flexDirection: "column",
  },
  header: {
    background: "#212529",
    color: "#fff",
    padding: "1rem 2rem",
    display: "flex",
    alignItems: "baseline",
    gap: "1rem",
    flexWrap: "wrap",
  },
  title: {
    margin: 0,
    fontSize: "1.3rem",
    fontWeight: 700,
  },
  version: {
    fontSize: "0.8rem",
    color: "#adb5bd",
  },
  body: {
    display: "flex",
    gap: "1.5rem",
    padding: "1.5rem 2rem",
    alignItems: "flex-start",
    flexWrap: "wrap",
    flex: 1,
  },
  sidebar: {
    flexShrink: 0,
    width: "340px",
    display: "flex",
    flexDirection: "column",
    gap: "0.5rem",
  },
  main: {
    flex: 1,
    minWidth: "0",
    display: "flex",
    flexDirection: "column",
    gap: "1rem",
  },
  error: {
    padding: "0.75rem 1rem",
    background: "#f8d7da",
    color: "#842029",
    borderRadius: "6px",
    border: "1px solid #f5c2c7",
    fontSize: "0.9rem",
    whiteSpace: "pre-wrap",
    wordBreak: "break-word",
  },
  placeholder: {
    padding: "2rem",
    background: "#fff",
    borderRadius: "8px",
    border: "1px solid #dee2e6",
    color: "#495057",
    display: "flex",
    flexDirection: "column",
    gap: "0.75rem",
  },
  placeholderHeading: {
    margin: 0,
    fontSize: "1.05rem",
    color: "#212529",
  },
  placeholderBody: {
    margin: 0,
    fontSize: "0.9rem",
    lineHeight: 1.5,
  },
  coverageWarn: {
    padding: "0.5rem 0.75rem",
    background: "#fff3cd",
    border: "1px solid #ffe69c",
    color: "#664d03",
    borderRadius: "4px",
    fontSize: "0.78rem",
  },
  footer: {
    padding: "0.75rem 2rem 1.25rem 2rem",
    fontSize: "0.75rem",
    color: "#868e96",
    lineHeight: 1.5,
  },
};
