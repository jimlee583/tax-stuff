# tax-stuff

Lump-sum settlement gross-up calculator. Given a court-awarded lump-sum
amount that compensates a person for wages they would have earned across
several past years, this tool computes the **augmented payout** that
leaves the recipient with the same after-tax cash they would have netted
had the wages been paid out in the original years (taxed in each of those
years at their actual brackets).

Built as a FastAPI + React app with the same dev structure as the
companion `sat-solar-beta-app`: backend in `backend/` (uv + FastAPI +
Uvicorn, containerized with a multi-stage Dockerfile), frontend in
`frontend/` (Vite + React 19 + TypeScript). The Vite dev server proxies
`/api` to the local backend so dev parity is preserved.

---

## The problem this solves

A person is awarded a $100,000 lump-sum settlement covering $20,000/yr in
lost wages over the past 5 years.

- If they had been paid the wages year-by-year, each $20,000 would have
  stacked on their actual AGI in that year, taxed at their then-current
  marginal federal rate.
- Paid as a single $100,000 lump sum in the current year, the entire
  amount stacks on their current-year AGI in one go and pushes the
  recipient into materially higher brackets.

The tool quantifies the difference and recommends a **grossed-up payout
amount L_aug** such that, after the recipient pays the higher
current-year tax on `L_aug`, they net the same dollars as if the wages
had been paid out each year.

---

## How the math works

Let:

- `L` = basic lump sum (e.g. `$100,000`)
- `N` = number of lookback years
- `s = L / N` = uniform per-year share
- `tax(year, status, agi) = federal_tax(max(0, agi - std_deduction(year, status)),
  brackets(year, status))`

### Past-year extra tax (would-have-been)

```
T_past = Σ_i [ tax(y_i, status_past, agi_i + s) − tax(y_i, status_past, agi_i) ]
```

### Current-year extra tax as a function of the actual payout `X`

```
ΔT_current(X) = tax(y_c, status_c, agi_c + X) − tax(y_c, status_c, agi_c)
```

### Simple delta (NOT a full gross-up)

```
extra_award_simple = ΔT_current(L) − T_past
```

This covers only the raw tax delta. The extra payout is itself taxable,
so the recipient is **not** made whole.

### True iterative gross-up

We want the recipient's after-tax cash from a lump sum of `L_aug` to
equal what they would have netted across the past years from receiving
`s` per year:

```
L_aug − ΔT_current(L_aug)  =  L − T_past
```

Equivalently, find the root of:

```
f(X) = X − ΔT_current(X) − (L − T_past)
```

`f` is monotonic non-decreasing in `X` (because the marginal tax rate is
strictly less than 1 in every bracket), so the calculator solves it by
bisection on `[L, L · 2 + …]` and converges to within `$0.01` in fewer
than 30 iterations for any realistic input.

### Worked example — the user's stated scenario

- `L = $100,000`, `N = 5`, share = `$20,000`
- Lookback years = 2020, 2021, 2022, 2023, 2024
- Lookback AGIs = `$20,000` each, filing status Single
- Award year = 2026, current AGI `$20,000`, filing status Single

Result:

| Quantity                                              | Value          |
|-------------------------------------------------------|----------------|
| `T_past` (sum of past-year extras)                    | `$11,619.00`   |
| `ΔT_current(L)` (lump-sum tax on `L`)                 | `$17,222.00`   |
| Simple extra award                                    | `$5,603.00`    |
| **Recommended grossed-up payout `L_aug`**             | **`$107,334.21`** |
| Extra to add on top of the basic `L`                  | `$7,334.21`    |

The past shares stay inside the 12% federal bracket; the lump sum on top
of the current AGI pushes into the 24% bracket.

---

## Project structure

```
tax-stuff/
├── README.md                       (this file)
├── .gitignore
├── backend/
│   ├── pyproject.toml
│   ├── .python-version
│   ├── Dockerfile                  (multi-stage uv build, Cloud-Run-ready)
│   ├── .dockerignore
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                 (FastAPI app + CORS)
│   │   ├── models.py               (Pydantic request/response schemas)
│   │   ├── routers/
│   │   │   ├── __init__.py
│   │   │   └── grossup.py          (POST /api/grossup, GET /api/grossup/coverage)
│   │   └── services/
│   │       ├── __init__.py
│   │       ├── tax_data.py         (bracket + std-ded tables, 2010-2026)
│   │       ├── tax_calc.py         (federal_income_tax bracket evaluator)
│   │       └── grossup.py          (gross-up solver: simple delta + bisection)
│   └── tests/
│       ├── __init__.py
│       ├── test_tax_data.py        (landmark IRS values)
│       ├── test_tax_calc.py        (hand-computed bracket math)
│       ├── test_grossup.py         (closed-form check + invariants)
│       └── test_api.py             (FastAPI TestClient integration)
└── frontend/
    ├── package.json                (React 19 + Vite 6 + TypeScript)
    ├── tsconfig.json
    ├── vite.config.ts              (proxies /api to localhost:8008)
    ├── index.html
    └── src/
        ├── main.tsx
        ├── App.tsx
        ├── vite-env.d.ts
        ├── api/
        │   ├── client.ts           (apiUrl + apiFetch wrapper)
        │   └── grossup.ts          (POST /api/grossup caller)
        ├── components/
        │   ├── InputPanel.tsx      (lump sum, current year/AGI/status, N, lookback status)
        │   ├── PerYearTable.tsx    (editable year + AGI rows)
        │   ├── ResultPanel.tsx     (three cards + headline + breakdown)
        │   └── BreakdownTable.tsx  (per-year baseline vs augmented tax)
        └── types/
            └── grossup.ts          (request/response/coverage TS types)
```

---

## Local development

### Backend

Requires [uv](https://docs.astral.sh/uv/).

```bash
cd backend
uv sync
uv run uvicorn app.main:app --reload --port 8008
```

The API is available at `http://localhost:8008` and the auto-generated
interactive docs at `http://localhost:8008/docs`.

> The backend uses port `8008` so it can run concurrently with the
> companion `sat-solar-beta-app` backend on `8005` (and any other dev
> server already occupying `8006`/`8007`).

### Backend tests

```bash
cd backend
uv run pytest
```

The suite covers the bracket data table, the bracket evaluator (with
hand-computed examples and a high-income span across all 7 TCJA-era
brackets), the gross-up solver (with both a closed-form single-bracket
check and an after-tax-invariant assertion across multiple bracket
crossings), and the FastAPI endpoint via `TestClient`.

### Frontend

Requires Node.js >= 18.

```bash
cd frontend
npm install
npm run dev
```

The dev server starts at `http://localhost:5173` and proxies `/api/...`
to the backend on port 8008 via `vite.config.ts`.

---

## API

### `GET /health`

```json
{"status": "ok"}
```

### `GET /api/grossup/coverage`

```json
{
  "min_year": 2010,
  "max_year": 2026,
  "filing_statuses": ["single", "mfj", "mfs", "hoh"]
}
```

### `POST /api/grossup`

**Request:**

```json
{
  "lump_sum_usd": 100000,
  "lookback_years": [2020, 2021, 2022, 2023, 2024],
  "lookback_agis": [20000, 20000, 20000, 20000, 20000],
  "lookback_filing_status": "single",
  "current_year": 2026,
  "current_agi": 20000,
  "current_filing_status": "single"
}
```

Validation rules (rejected with HTTP 422):

- `lump_sum_usd > 0`
- `len(lookback_years) == len(lookback_agis) >= 1`
- Each lookback year in `[2010, 2025]`, all unique not enforced server-side
  but each must be `< current_year`
- `current_year` in `[2011, 2026]`, strictly greater than every lookback year
- `current_agi >= 0`, all `lookback_agis >= 0`
- `lookback_filing_status` and `current_filing_status` each one of
  `"single" | "mfj" | "mfs" | "hoh"`

**Response (abridged — see `backend/app/models.py` for the full schema):**

```jsonc
{
  "lump_sum_usd": 100000.0,
  "per_year_share_usd": 20000.0,
  "lookback_year_count": 5,
  "lookback_breakdown": [
    {
      "year": 2020,
      "filing_status": "single",
      "agi": 20000.0,
      "added_income": 20000.0,
      "standard_deduction": 12400.0,
      "baseline_taxable_income": 7600.0,
      "baseline_tax": 760.0,
      "augmented_taxable_income": 27600.0,
      "augmented_tax": 3114.5,
      "extra_tax": 2354.5,
      "top_marginal_rate": 0.12
    }
    /* … one entry per lookback year … */
  ],
  "t_past_total_usd": 11619.0,
  "current_breakdown_simple":  { "...": "year breakdown for lump sum L"     },
  "current_breakdown_grossup": { "...": "year breakdown for lump sum L_aug" },
  "extra_tax_current_simple_usd": 17222.0,
  "extra_award_simple_usd": 5603.0,
  "recommended_grossed_up_lump_sum_usd": 107334.21,
  "extra_to_add_grossup_usd": 7334.21,
  "grossup_iterations": 24,
  "grossup_residual_usd": 0.000716
}
```

---

## Tax data — sources and coverage

Bracket schedules and standard deductions are hard-coded for tax years
**2010 through 2026**, all four federal filing statuses
(`single`, `mfj`, `mfs`, `hoh`). Values come from the IRS Revenue
Procedures that publish the inflation-indexed amounts each year:

| Year(s)  | Source Rev. Proc. |
|----------|-------------------|
| 2010     | Rev. Proc. 2009-50 |
| 2011-12  | Rev. Proc. 2011-12, 2011-52 |
| 2013     | Rev. Proc. 2013-15 (introduced the 39.6% top bracket) |
| 2014-17  | Rev. Proc. 2013-35 → 2016-55 |
| 2018     | Rev. Proc. 2018-18 (TCJA reshape: 7 brackets at 10/12/22/24/32/35/37%, std-ded near-doubled) |
| 2019-23  | Rev. Proc. 2018-57 → 2022-38 |
| 2024     | Rev. Proc. 2023-34 |
| 2025     | Rev. Proc. 2024-40 |
| 2026     | Rev. Proc. 2025-32 |

Values are spot-checked in `backend/tests/test_tax_data.py`. If
subsequent legislation modifies the published Rev. Proc. amounts (e.g.
mid-year inflation re-indexing or one-off adjustments), update
`backend/app/services/tax_data.py` and re-run the test suite.

---

## Limitations

- **Federal income tax only** — no state income tax, no FICA/SECA
  (settlements for lost wages may have FICA implications), no AMT, no
  NIIT, no QBI deduction, no credits, no itemized deductions.
- **Standard deduction model** — taxable income is computed as
  `max(0, AGI − std_deduction(year, status))`. The tool does not
  currently support itemized deductions or above-the-line adjustments.
- **Uniform split of the lump sum** — the lump sum is divided into `N`
  equal shares across the lookback years. Uneven historical loss is not
  yet supported.
- **Single global filing status for lookback years** — the tool does
  not yet support per-year filing-status changes (e.g. marriage or
  divorce mid-period).
- **Marginal stacking model** — the calculator assumes the lump sum (or
  per-year share) stacks on top of the recipient's reported AGI; it does
  not model phase-outs of credits/deductions, AGI-dependent thresholds,
  or any non-bracket interactions.
- **Bracket data accuracy** — values are best-effort transcriptions of
  the published IRS Revenue Procedures. Verify against an authoritative
  source before relying on the output for an actual settlement.
