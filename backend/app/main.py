"""FastAPI application entry point."""

import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers import grossup


def _parse_allowed_origins() -> list[str]:
    raw = os.environ.get("ALLOWED_ORIGINS", "http://localhost:5173")
    return [origin.strip() for origin in raw.split(",") if origin.strip()]


app = FastAPI(
    title="Tax Lump-Sum Gross-Up Calculator",
    version="1.0.0",
    description=(
        "Compute the federal-tax-neutral payout for a multi-year wage "
        "settlement that is awarded in a single year. Solves for the "
        "grossed-up lump sum that leaves the recipient with the same "
        "after-tax cash they would have received had the wages been paid "
        "out across the original lost-wage years."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_parse_allowed_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(grossup.router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
