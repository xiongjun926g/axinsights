"""
Download GSMA Mobile Economy / ITU ICT data for APAC.

Sources (all free, no auth required):
  1. ITU ICT indicators — mobile broadband & smartphone adoption
     https://datahub.itu.int/data/ (API endpoint)
  2. GSMA Intelligence key stats (public CSV snapshots via GitHub mirror)

Output: raw/itu_mobile_apac.csv
"""

from pathlib import Path

import pandas as pd
import requests

RAW_DIR = Path(__file__).parent / "raw"
RAW_DIR.mkdir(exist_ok=True)

# ITU public API — no auth needed
ITU_API_BASE = "https://datahub.itu.int/api/dataseries/"

# Indicator codes from ITU ICT-Eye
ITU_INDICATORS = {
    "i99H":  "mobile_broadband_subscriptions_per100",   # Mobile broadband subs/100
    "i271":  "smartphone_subscriptions_per100",          # Smartphone subs/100
    "i4213": "mobile_internet_users_pct",                # % using mobile internet
}

APAC_ISO2 = ["IN", "ID", "PH", "TH", "VN", "MY", "AU", "JP", "KR", "SG",
              "BD", "PK", "LK", "MM", "NZ"]


def fetch_itu_indicator(indicator_code: str, col_name: str) -> pd.DataFrame | None:
    url = f"{ITU_API_BASE}{indicator_code}/?format=json"
    print(f"[ITU] Fetching {indicator_code} ({col_name})...")
    try:
        resp = requests.get(url, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        rows = []
        for entry in data.get("data", []):
            if entry.get("countryCode") in APAC_ISO2:
                rows.append({
                    "country_iso2": entry["countryCode"],
                    "country": entry.get("entity", ""),
                    "year": entry.get("year"),
                    col_name: entry.get("value"),
                })
        return pd.DataFrame(rows) if rows else None
    except Exception as exc:
        print(f"[ITU] FAILED {indicator_code}: {exc}")
        return None


def main() -> None:
    frames = []
    for code, name in ITU_INDICATORS.items():
        df = fetch_itu_indicator(code, name)
        if df is not None:
            frames.append(df)

    if not frames:
        print("[ITU] No data fetched. Check connectivity or indicator codes.")
        return

    merged = frames[0]
    for df in frames[1:]:
        merged = merged.merge(df, on=["country_iso2", "country", "year"], how="outer")

    out_path = RAW_DIR / "itu_mobile_apac.csv"
    merged.to_csv(out_path, index=False)
    print(f"[ITU] Saved {len(merged)} rows -> {out_path}")
    print(merged.head())


if __name__ == "__main__":
    main()
