"""Count CVEs published per year from the NIST NVD API (rejected excluded).

Updates data/raw/nvd/cve_counts.json for the years given (default: the last
two), querying quarter by quarter because the API caps a date range at 120
days. No API key: the script sleeps between calls to respect NVD's limits.
Then run model/build_public_series.py (build_cves) to refresh the CSV.

Run from the project root:  python model/fetch_nvd_counts.py [year ...]
"""
from __future__ import annotations

import datetime as dt
import json
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "raw" / "nvd" / "cve_counts.json"
URL = ("https://services.nvd.nist.gov/rest/json/cves/2.0?noRejected"
       "&resultsPerPage=1&pubStartDate={s}T00:00:00.000"
       "&pubEndDate={e}T23:59:59.999")
QUARTERS = [("01-01", "03-31"), ("04-01", "06-30"), ("07-01", "09-30"),
            ("10-01", "12-31")]


def count(year: int) -> tuple[int, str]:
    """Total CVEs published in the year; also returns the last date covered."""
    today = dt.date.today().isoformat()
    tot, last = 0, ""
    for s, e in QUARTERS:
        start, end = f"{year}-{s}", f"{year}-{e}"
        if start > today:
            break
        end = min(end, today)
        req = urllib.request.Request(URL.format(s=start, e=end),
                                     headers={"User-Agent": "ai-value-chain-dashboard/1.0"})
        for attempt in range(4):
            try:
                with urllib.request.urlopen(req, timeout=60) as r:
                    tot += json.load(r)["totalResults"]
                break
            except Exception as ex:            # rate limit or timeout: retry
                print("retry", start, ex, file=sys.stderr)
                time.sleep(10)
        last = end
        time.sleep(6.5)
    return tot, last


def main() -> None:
    years = [int(a) for a in sys.argv[1:]] or [dt.date.today().year - 1,
                                                dt.date.today().year]
    data = json.loads(OUT.read_text()) if OUT.exists() else {}
    for y in years:
        n, last = count(y)
        data[str(y)] = n
        print(y, n, "through", last)
    OUT.write_text(json.dumps(dict(sorted(data.items())), indent=1))


if __name__ == "__main__":
    main()
