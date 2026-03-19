"""
World Bank Open Data Collector
收集APAC各国宏观经济和互联网/移动相关指标

免费公开API: https://api.worldbank.org/v2/
无需API Key
"""

import requests
import pandas as pd
import json
import time
from pathlib import Path

OUTPUT_DIR = Path(__file__).parent / "raw"
OUTPUT_DIR.mkdir(exist_ok=True)

# APAC核心市场 (ISO 3166-1 alpha-2)
APAC_COUNTRIES = {
    "IN": "India",
    "ID": "Indonesia",
    "JP": "Japan",
    "KR": "South Korea",
    "PH": "Philippines",
    "TH": "Thailand",
    "VN": "Vietnam",
    "MY": "Malaysia",
    "SG": "Singapore",
    "AU": "Australia",
    "NZ": "New Zealand",
    "PK": "Pakistan",
    "BD": "Bangladesh",
    "TW": "Taiwan",
    "HK": "Hong Kong",
}

# 关键指标 (World Bank indicator codes)
INDICATORS = {
    "IT.NET.USER.ZS": "internet_users_pct",          # 互联网用户占比(%)
    "IT.CEL.SETS.P2": "mobile_subscriptions_per100", # 每100人移动订阅数
    "NY.GDP.PCAP.CD": "gdp_per_capita_usd",          # 人均GDP(美元)
    "SP.POP.TOTL": "population_total",               # 总人口
    "NY.GDP.MKTP.CD": "gdp_total_usd",               # GDP总量
    "IT.NET.BBND.P2": "broadband_per100",            # 每100人宽带订阅
    "BX.GSR.CCIS.ZS": "ict_service_exports_pct",    # ICT服务出口占比
}

BASE_URL = "https://api.worldbank.org/v2"


def fetch_indicator(indicator_code: str, countries: list[str], start_year: int = 2015, end_year: int = 2023) -> pd.DataFrame:
    country_str = ";".join(countries)
    url = f"{BASE_URL}/country/{country_str}/indicator/{indicator_code}"
    params = {
        "format": "json",
        "per_page": 1000,
        "date": f"{start_year}:{end_year}",
    }

    print(f"  Fetching {indicator_code} ...")
    try:
        resp = requests.get(url, params=params, timeout=30)
        resp.raise_for_status()
        data = resp.json()

        if not data or len(data) < 2:
            print(f"  [WARN] No data for {indicator_code}")
            return pd.DataFrame()

        records = data[1]
        if not records:
            return pd.DataFrame()

        rows = []
        for r in records:
            rows.append({
                "country_code": r["country"]["id"],
                "country_name": r["country"]["value"],
                "year": int(r["date"]),
                "value": r["value"],
            })

        return pd.DataFrame(rows)

    except Exception as e:
        print(f"  [ERROR] {indicator_code}: {e}")
        return pd.DataFrame()


def main():
    print("=== World Bank Data Collection ===")
    print(f"Markets: {list(APAC_COUNTRIES.keys())}")

    country_codes = list(APAC_COUNTRIES.keys())
    all_dfs = []

    for code, col_name in INDICATORS.items():
        df = fetch_indicator(code, country_codes)
        if not df.empty:
            df["indicator_code"] = code
            df["indicator_name"] = col_name
            all_dfs.append(df)
        time.sleep(0.5)  # polite rate limiting

    if not all_dfs:
        print("[ERROR] No data collected.")
        return

    # 合并长格式
    long_df = pd.concat(all_dfs, ignore_index=True)
    long_df.to_csv(OUTPUT_DIR / "worldbank_long.csv", index=False)
    print(f"\nLong format saved: {len(long_df)} rows")

    # 转宽格式（最新年份）
    latest = (
        long_df.dropna(subset=["value"])
        .sort_values("year", ascending=False)
        .groupby(["country_code", "country_name", "indicator_name"])
        .first()
        .reset_index()
    )
    wide_df = latest.pivot_table(
        index=["country_code", "country_name"],
        columns="indicator_name",
        values=["value", "year"],
    )
    wide_df.columns = [f"{col[1]}_{col[0]}" if col[0] == "year" else col[1] for col in wide_df.columns]
    wide_df = wide_df.reset_index()
    wide_df.to_csv(OUTPUT_DIR / "worldbank_wide_latest.csv", index=False)
    print(f"Wide format (latest year) saved: {len(wide_df)} rows")

    # 时序数据（各国互联网渗透率趋势）
    internet_ts = long_df[long_df["indicator_name"] == "internet_users_pct"].copy()
    internet_ts = internet_ts.dropna(subset=["value"]).sort_values(["country_code", "year"])
    internet_ts.to_csv(OUTPUT_DIR / "worldbank_internet_timeseries.csv", index=False)
    print(f"Internet penetration timeseries saved: {len(internet_ts)} rows")

    print("\n[DONE] World Bank data collection complete.")
    print(f"Files saved to: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
