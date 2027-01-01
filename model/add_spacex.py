"""Add SpaceX (which owns xAI) to the hyperscaler datasets.

SpaceX listed in 2026 (NASDAQ: SPCX). Annual figures come from its S-1/A
(audited 2023-2025, accession 0001628280-26-040364); quarterly capex and
nine-month cash flow from its 10-Q XBRL (cached in
data/raw/edgar/spacex_facts.json by model/edgar.py).

Run after model/build_capex_dataset.py (which rewrites the CSVs without
SpaceX), then rebuild capex_by_layer:
    python model/build_capex_dataset.py
    python model/add_spacex.py
    python model/build_capex_by_layer.py

Idempotent: existing SpaceX rows are replaced.
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"
FACTS = ROOT / "data" / "raw" / "edgar" / "spacex_facts.json"
CO = "SpaceX"
S1 = "S-1/A (0001628280-26-040364)"

# S-1/A consolidated statements, $M
CAPEX = {2023: 4415, 2024: 11163, 2025: 20737}          # purchases of PP&E
OCF = {2023: 4520, 2024: 5776, 2025: 6785}
OP_INC = {2023: -3505, 2024: 466, 2025: -2589}          # income (loss) from ops
ASSETS = {2024: 57062, 2025: 92079}
CUR_LIAB = {2024: 11791, 2025: 21400}
Q1_CAPEX = {"2025-03-31": 4140, "2026-03-31": 10107}    # S-1/A interim
# Q4 2026 capex guidance $35-40B (Q3 2026 results, Oct-2026, per sec-api and
# Blockspace); fiscal 2026 = nine-month actual + Q4 guidance
Q4_GUIDE = (35000, 40000)


def ytd_capex() -> dict[str, float]:
    """Year-to-date capex by period end from the 10-Q XBRL, $M."""
    f = json.loads(FACTS.read_text())
    units = f["facts"]["us-gaap"]["PaymentsToAcquirePropertyPlantAndEquipment"][
        "units"]["USD"]
    return {u["end"]: u["val"] / 1e6 for u in units
            if u.get("form") == "10-Q" and u.get("start", "")[5:] == "01-01"}


def upsert(path: Path, rows: list[dict]) -> pd.DataFrame:
    df = pd.read_csv(path)
    df = df[df["company"] != CO]
    df = pd.concat([df, pd.DataFrame(rows)], ignore_index=True)
    df.to_csv(path, index=False)
    return df


def main() -> None:
    upsert(PROC / "hyperscaler_capex.csv", [
        {"company": CO, "fiscal_year": y, "capex_usd_m": v, "fy_end_month": 12,
         "source_type": "S-1/A", "source_doc": S1, "source_page": "",
         "note": "Purchases of PP&E; includes xAI (AI segment) and Starlink"}
        for y, v in CAPEX.items()])
    upsert(PROC / "hyperscaler_ocf.csv", [
        {"company": CO, "fiscal_year": y, "ocf_usd_m": v, "source_type": "S-1/A",
         "source_doc": S1} for y, v in OCF.items()])

    ytd = ytd_capex()
    q = dict(Q1_CAPEX)
    q["2025-06-30"] = ytd["2025-06-30"] - Q1_CAPEX["2025-03-31"]
    q["2025-09-30"] = ytd["2025-09-30"] - ytd["2025-06-30"]
    q["2025-12-31"] = CAPEX[2025] - ytd["2025-09-30"]
    q["2026-06-30"] = ytd["2026-06-30"] - Q1_CAPEX["2026-03-31"]
    q["2026-09-30"] = ytd["2026-09-30"] - ytd["2026-06-30"]
    upsert(PROC / "hyperscaler_capex_quarterly.csv", [
        {"company": CO, "period_end": d, "capex_usd_m": round(v),
         "source_type": "S-1/A and 10-Q (EDGAR XBRL)"}
        for d, v in sorted(q.items())])

    upsert(PROC / "hyperscaler_returns.csv", [
        {"company": CO, "year": y, "ebit_m": OP_INC[y],
         "cap_employed_m": ASSETS[y] - CUR_LIAB[y],
         "roce_pct": round(OP_INC[y] / (ASSETS[y] - CUR_LIAB[y]) * 100, 1)}
        for y in ASSETS])

    nine = ytd["2026-09-30"]
    lo, hi = (nine + g for g in Q4_GUIDE)
    upsert(PROC / "capex_guidance_2026.csv", [{
        "company": CO, "year": 2026, "capex_low_b": round(lo / 1000, 1),
        "capex_mid_b": round((lo + hi) / 2000, 1),
        "capex_high_b": round(hi / 1000, 1),
        "definition": "Purchases of PP&E (calendar year)",
        "source": "Q3'26 results (Oct-2026)",
        "source_url": "https://sec-api.io/insights/financial-analysis-of-spacex-spcx-q3-2026-earnings",
        "note": f"Nine-month actual ${nine / 1000:.1f}B (10-Q) plus Q4 guidance "
                "of $35-40B; about 84% of Q3 capex went to the AI segment (xAI)"}])
    print("quarterly", {d: round(v) for d, v in sorted(q.items())})
    print("2026E", round(lo / 1000, 1), round(hi / 1000, 1))


if __name__ == "__main__":
    main()
