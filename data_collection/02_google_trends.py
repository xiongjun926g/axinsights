"""
Google Trends Data Collector (via pytrends)
收集APAC各国主要App品类的搜索趋势

免费公开: trends.google.com
pytrends是非官方wrapper，无需API Key
"""

import pandas as pd
import time
import random
from pathlib import Path
from pytrends.request import TrendReq

OUTPUT_DIR = Path(__file__).parent / "raw"
OUTPUT_DIR.mkdir(exist_ok=True)

# APAC国家代码 (Google Trends geo codes)
APAC_GEO = {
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
    "PK": "Pakistan",
    "BD": "Bangladesh",
}

# App品类关键词（每组最多5个）
KEYWORD_GROUPS = {
    "gaming": ["mobile game", "gaming app", "online game", "puzzle game", "battle royale"],
    "ecommerce": ["online shopping", "shopping app", "ecommerce app", "buy online", "delivery app"],
    "fintech": ["mobile payment", "digital wallet", "mobile banking", "money transfer", "payment app"],
    "social": ["social media app", "video app", "short video", "chat app", "messaging app"],
    "entertainment": ["streaming app", "music app", "video streaming", "podcast app", "OTT app"],
    "productivity": ["productivity app", "work app", "office app", "note app", "task manager"],
}


def fetch_trends_by_country(pytrends: TrendReq, keywords: list[str], geo: str, timeframe: str = "today 5-y") -> pd.DataFrame:
    try:
        pytrends.build_payload(keywords, cat=0, timeframe=timeframe, geo=geo, gprop="")
        df = pytrends.interest_over_time()
        if df.empty:
            return pd.DataFrame()
        df = df.drop(columns=["isPartial"], errors="ignore")
        df["geo"] = geo
        return df.reset_index()
    except Exception as e:
        print(f"    [ERROR] geo={geo}: {e}")
        return pd.DataFrame()


def fetch_regional_interest(pytrends: TrendReq, keywords: list[str], timeframe: str = "today 5-y") -> pd.DataFrame:
    """获取各国相对搜索量（regionwise）"""
    try:
        pytrends.build_payload(keywords, cat=0, timeframe=timeframe, geo="", gprop="")
        df = pytrends.interest_by_region(resolution="COUNTRY", inc_low_vol=False, inc_geo_code=True)
        if df.empty:
            return pd.DataFrame()
        return df.reset_index()
    except Exception as e:
        print(f"    [ERROR] regional interest: {e}")
        return pd.DataFrame()


def main():
    print("=== Google Trends Data Collection ===")
    print("Note: Using pytrends (unofficial API). Rate limits apply.\n")

    pytrends = TrendReq(hl="en-US", tz=360, timeout=(10, 25), retries=2, backoff_factor=0.5)

    # 1. 各国时序趋势（只取前几个国家避免429）
    print("[1] Collecting time-series trends by country...")
    ts_dfs = []
    priority_geos = ["IN", "ID", "PH", "MY", "SG", "TH"]

    for category, keywords in KEYWORD_GROUPS.items():
        print(f"\n  Category: {category}")
        for geo in priority_geos:
            print(f"    geo={geo} ...", end=" ")
            df = fetch_trends_by_country(pytrends, keywords[:3], geo, timeframe="today 5-y")  # 只取前3词避免限流
            if not df.empty:
                df["category"] = category
                df["geo"] = geo
                ts_dfs.append(df)
                print(f"OK ({len(df)} rows)")
            else:
                print("empty")
            time.sleep(random.uniform(3, 6))  # 随机延迟避免限流

    if ts_dfs:
        ts_df = pd.concat(ts_dfs, ignore_index=True)
        ts_df.to_csv(OUTPUT_DIR / "gtrends_timeseries.csv", index=False)
        print(f"\nTimeseries saved: {len(ts_df)} rows")

    # 2. 全球各国相对搜索量（找到APAC热点）
    print("\n[2] Collecting regional interest (global comparison)...")
    regional_dfs = []

    for category, keywords in KEYWORD_GROUPS.items():
        print(f"  Category: {category} ...", end=" ")
        df = fetch_regional_interest(pytrends, keywords[:3])
        if not df.empty:
            df["category"] = category
            # 只保留APAC国家
            apac_codes = list(APAC_GEO.keys())
            df_apac = df[df["geoCode"].isin(apac_codes)] if "geoCode" in df.columns else df
            regional_dfs.append(df_apac)
            print(f"OK ({len(df_apac)} APAC rows)")
        else:
            print("empty")
        time.sleep(random.uniform(4, 8))

    if regional_dfs:
        regional_df = pd.concat(regional_dfs, ignore_index=True)
        regional_df.to_csv(OUTPUT_DIR / "gtrends_regional.csv", index=False)
        print(f"Regional interest saved: {len(regional_df)} rows")

    # 3. 相关搜索词（发现细分需求）
    print("\n[3] Collecting related queries for top categories...")
    related_all = []

    for category in ["gaming", "ecommerce", "fintech"]:
        keywords = KEYWORD_GROUPS[category][:3]
        try:
            pytrends.build_payload(keywords, timeframe="today 12-m", geo="")
            related = pytrends.related_queries()
            for kw, data in related.items():
                if data and data.get("top") is not None:
                    df = data["top"].copy()
                    df["keyword"] = kw
                    df["category"] = category
                    related_all.append(df)
        except Exception as e:
            print(f"  [ERROR] {category}: {e}")
        time.sleep(random.uniform(4, 7))

    if related_all:
        related_df = pd.concat(related_all, ignore_index=True)
        related_df.to_csv(OUTPUT_DIR / "gtrends_related_queries.csv", index=False)
        print(f"Related queries saved: {len(related_df)} rows")

    print("\n[DONE] Google Trends collection complete.")
    print(f"Files saved to: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
