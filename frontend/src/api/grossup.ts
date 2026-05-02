import type {
  CoverageResponse,
  GrossUpRequest,
  GrossUpResponse,
} from "../types/grossup";
import { apiFetch } from "./client";

export async function runGrossUp(
  req: GrossUpRequest,
): Promise<GrossUpResponse> {
  const res = await apiFetch("/api/grossup", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(req),
  });
  return res.json() as Promise<GrossUpResponse>;
}

export async function fetchCoverage(): Promise<CoverageResponse> {
  const res = await apiFetch("/api/grossup/coverage", { method: "GET" });
  return res.json() as Promise<CoverageResponse>;
}
