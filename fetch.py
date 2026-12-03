"""Download monthly series from FRED and Wikipedia (no API keys) into data/raw/."""

import csv
import json
from datetime import date
from pathlib import Path
from urllib.request import Request, urlopen

SERIES = {
    # name: FRED series id
    "eggs": "APU0000708111",  # BLS average price, Grade A large, $/dozen, US city average
    "corn": "PMAIZMTUSDM",  # global corn price, $/metric ton (feed cost)
    "diesel": "GASDESM",  # US on-highway diesel, $/gallon (transport cost)
    "wholesale": "WPU017107",  # BLS producer price index, eggs for fresh use (farm/wholesale)
}
# Public attention to bird flu: monthly English Wikipedia pageviews (free, no key,
# available from July 2015). Stands in for news coverage of outbreaks.
WIKI_ARTICLES = ("Avian_influenza", "Influenza_A_virus_subtype_H5N1")
RAW = Path(__file__).parent / "data" / "raw"


def fetch_attention() -> None:
    this_month = date.today().replace(day=1)
    totals: dict[str, int] = {}
    for article in WIKI_ARTICLES:
        url = ("https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/"
               f"en.wikipedia/all-access/user/{article}/monthly/2015070100/{this_month:%Y%m%d}00")
        req = Request(url, headers={"User-Agent": "egg-price-baseline/0.1"})
        with urlopen(req, timeout=60) as resp:
            items = json.load(resp)["items"]
        for item in items:
            month = f"{item['timestamp'][:4]}-{item['timestamp'][4:6]}-01"
            if month < this_month.isoformat():  # skip the unfinished current month
                totals[month] = totals.get(month, 0) + item["views"]
    with open(RAW / "attention.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["observation_date", "birdflu_pageviews"])
        w.writerows(sorted(totals.items()))
    print(f"{'attention':9s} wikipedia pageviews {len(totals)} rows")


def main() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    for name, series_id in SERIES.items():
        url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}"
        with urlopen(url, timeout=60) as resp:
            body = resp.read()
        (RAW / f"{name}.csv").write_bytes(body)
        rows = body.count(b"\n") - 1
        print(f"{name:9s} {series_id:19s} {rows} rows")
    fetch_attention()


if __name__ == "__main__":
    main()
