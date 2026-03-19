"""
Download Google Trends data for popular app categories in APAC countries.

Uses pytrends (unofficial Google Trends API).
Output: raw/google_trends_<geo>_<category>.csv

Note: Google Trends returns relative interest (0-100), not absolute downloads.
Useful as a demand-side proxy variable.
"""

import time
from pathlib import Path

import pandas as pd
from pytrends.request import TrendReq

RAW_DIR = Path(__file__).parent / "raw"
RAW_DIR.mkdir(exist_ok=True)

# (geo_code, country_name)
APAC_GEOS = [
    ("IN", "India"),
    ("ID", "Indonesia"),
    ("PH", "Philippines"),
    ("TH", "Thailand"),
    ("VN", "Vietnam"),
    ("MY", "Malaysia"),
    ("AU", "Australia"),
    ("JP", "Japan"),
    ("KR", "South Korea"),
    ("SG", "Singapore"),
]

# App category keywords to track
APP_CATEGORIES = [
    ["mobile game", "casual game", "puzzle game"],
    ["food delivery app", "grocery delivery"],
    ["e-commerce app", "online shopping"],
    ["fintech app", "mobile payment", "digital wallet"],
    ["streaming app", "video streaming"],
    ["ride hailing", "transportation app"],
]

TIMEFRAME = "2020-01-01 2024-12-31"


def fetch_geo_category(pytrends: TrendReq, geo: str, keywords: list[str]) -> pd.DataFrame | None:
    try:
        pytrends.build_payload(keywords, cat=0, timeframe=TIMEFRAME, geo=geo, gprop="")
        df = pytrends.interest_over_time()
        if df.empty:
            return None
        df = df.drop(columns=["isPartial"], errors="ignore")
        df["geo"] = geo
        return df.reset_index()
    except Exception as exc:
        print(f"[trends] Error geo={geo} kw={keywords}: {exc}")
        return None


def main() -> None:
    pytrends = TrendReq(hl="en-US", tz=360, timeout=(10, 25))
    all_frames = []

    for geo, country in APAC_GEOS:
        for kw_group in APP_CATEGORIES:
            print(f"[trends] {country} ({geo}) | {kw_group[0]}...")
            df = fetch_geo_category(pytrends, geo, kw_group)
            if df is not None:
                df["country"] = country
                all_frames.append(df)
            time.sleep(2)  # avoid rate limiting

    if not all_frames:
        print("[trends] No data fetched.")
        return

    result = pd.concat(all_frames, ignore_index=True)
    out_path = RAW_DIR / "google_trends_apac.csv"
    result.to_csv(out_path, index=False)
    print(f"[trends] Saved {len(result)} rows -> {out_path}")
    print(result.head())


if __name__ == "__main__":
    main()
