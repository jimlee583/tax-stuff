"""Integration tests for the FastAPI gross-up endpoint."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_coverage():
    r = client.get("/api/grossup/coverage")
    assert r.status_code == 200
    body = r.json()
    assert body["min_year"] == 2010
    assert body["max_year"] == 2026
    assert set(body["filing_statuses"]) == {"single", "mfj", "mfs", "hoh"}


def test_grossup_user_example_roundtrip():
    """The user's stated example: $100k lump sum, 5 years × $20k AGI."""
    payload = {
        "lump_sum_usd": 100_000.0,
        "lookback_years": [2020, 2021, 2022, 2023, 2024],
        "lookback_agis": [20_000.0, 20_000.0, 20_000.0, 20_000.0, 20_000.0],
        "lookback_filing_status": "single",
        "current_year": 2026,
        "current_agi": 20_000.0,
        "current_filing_status": "single",
    }
    r = client.post("/api/grossup", json=payload)
    assert r.status_code == 200, r.text
    body = r.json()

    assert body["lump_sum_usd"] == 100_000.0
    assert body["per_year_share_usd"] == 20_000.0
    assert body["lookback_year_count"] == 5
    assert len(body["lookback_breakdown"]) == 5

    # Past extra tax should be positive (additional $20k stacked on $20k AGI
    # crosses the standard deduction in each year).
    assert body["t_past_total_usd"] > 0.0
    # Current-year extra tax should be much larger than per-year shares
    # because $100k all stacks at once.
    assert body["extra_tax_current_simple_usd"] > body["t_past_total_usd"]

    # The simple delta and the gross-up should both be positive (the lump
    # sum pushes the recipient into materially higher brackets).
    assert body["extra_award_simple_usd"] > 0.0
    assert body["extra_to_add_grossup_usd"] > body["extra_award_simple_usd"]
    assert (
        body["recommended_grossed_up_lump_sum_usd"]
        > body["lump_sum_usd"] + body["extra_award_simple_usd"]
    )

    # Solver convergence
    assert abs(body["grossup_residual_usd"]) <= 0.01


def test_validation_lookback_year_out_of_range():
    payload = {
        "lump_sum_usd": 100_000.0,
        "lookback_years": [2009],  # below supported range
        "lookback_agis": [20_000.0],
        "lookback_filing_status": "single",
        "current_year": 2026,
        "current_agi": 20_000.0,
        "current_filing_status": "single",
    }
    r = client.post("/api/grossup", json=payload)
    assert r.status_code == 422


def test_validation_current_year_must_be_after_lookback():
    payload = {
        "lump_sum_usd": 100_000.0,
        "lookback_years": [2024],
        "lookback_agis": [20_000.0],
        "lookback_filing_status": "single",
        "current_year": 2024,
        "current_agi": 20_000.0,
        "current_filing_status": "single",
    }
    r = client.post("/api/grossup", json=payload)
    assert r.status_code == 422


def test_validation_length_mismatch():
    payload = {
        "lump_sum_usd": 100_000.0,
        "lookback_years": [2024, 2023],
        "lookback_agis": [20_000.0],
        "lookback_filing_status": "single",
        "current_year": 2026,
        "current_agi": 20_000.0,
        "current_filing_status": "single",
    }
    r = client.post("/api/grossup", json=payload)
    assert r.status_code == 422


def test_validation_negative_lump_sum():
    payload = {
        "lump_sum_usd": -10.0,
        "lookback_years": [2024],
        "lookback_agis": [20_000.0],
        "lookback_filing_status": "single",
        "current_year": 2026,
        "current_agi": 20_000.0,
        "current_filing_status": "single",
    }
    r = client.post("/api/grossup", json=payload)
    assert r.status_code == 422
