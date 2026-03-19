"""
Download World Bank indicators for APAC countries.

Indicators collected (relevant to app download analysis):
  - IT.NET.USER.ZS  : Internet users (% of population)
  - IT.CEL.SETS.P2  : Mobile subscriptions per 100 people
  - NY.GDP.PCAP.CD  : GDP per capita (current USD)
  - SP.POP.TOTL     : Total population
  - IT.NET.BBND.P2  : Fixed broadband subscriptions per 100 people

Output: raw/worldbank_apac.csv
"""

from pathlib import Path

import pandas as pd
import wbgapi

RAW_DIR = Path(__file__).parent / "raw"
RAW_DIR.mkdir(exist_ok=True)

# APAC country ISO-3 codes (Google Play relevant markets)
APAC_COUNTRIES = [
    "AUS",  # Australia
    "BGD",  # Bangladesh
    "IND",  # India
    "IDN",  # Indonesia
    "JPN",  # Japan
    "KOR",  # South Korea
    "MYS",  # Malaysia
    "MMR",  # Myanmar
    "NZL",  # New Zealand
    "PAK",  # Pakistan
    "PHL",  # Philippines
    "SGP",  # Singapore
    "LKA",  # Sri Lanka
    "TWN",  # Taiwan
    "THA",  # Thailand
    "VNM",  # Vietnam
]

INDICATORS = {
    "IT.NET.USER.ZS": "internet_users_pct",
    "IT.CEL.SETS.P2": "mobile_subs_per100",
    "NY.GDP.PCAP.CD": "gdp_per_capita_usd",
    "SP.POP.TOTL": "population",
    "IT.NET.BBND.P2": "broadband_per100",
}

YEAR_RANGE = range(2015, 2025)


def fetch_indicator(indicator_code: str, col_name: str) -> pd.DataFrame:
    print(f"[worldbank] Fetching {indicator_code} ({col_name})...")
    df = wbgapi.data.DataFrame(
        indicator_code,
        economy=APAC_COUNTRIES,
        time=YEAR_RANGE,
    )
    df = df.reset_index().melt(
        id_vars="economy",
        var_name="year",
        value_name=col_name,
    )
    df["year"] = df["year"].astype(str).str.extract(r"(\d{4})").astype(int)
    return df


def main() -> None:
    frames = []
    for code, name in INDICATORS.items():
        try:
            frames.append(fetch_indicator(code, name))
        except Exception as exc:
            print(f"[worldbank] FAILED {code}: {exc}")

    if not frames:
        print("[worldbank] No data fetched.")
        return

    merged = frames[0]
    for df in frames[1:]:
        merged = merged.merge(df, on=["economy", "year"], how="outer")

    out_path = RAW_DIR / "worldbank_apac.csv"
    merged.to_csv(out_path, index=False)
    print(f"[worldbank] Saved {len(merged)} rows -> {out_path}")
    print(merged.head())


if __name__ == "__main__":
    main()
