"""
APAC App Download Analysis - Summary Report Generator
汇总所有收集的数据，生成关键洞察报告
"""

import pandas as pd
import json
from pathlib import Path

RAW_DIR = Path(__file__).parent / "raw"
REPORT_DIR = Path(__file__).parent / "reports"
REPORT_DIR.mkdir(exist_ok=True)

APAC_COUNTRIES = {
    "IN": "India", "ID": "Indonesia", "JP": "Japan", "KR": "South Korea",
    "PH": "Philippines", "TH": "Thailand", "VN": "Vietnam", "MY": "Malaysia",
    "SG": "Singapore", "AU": "Australia", "PK": "Pakistan", "BD": "Bangladesh",
    "NZ": "New Zealand",
}


def load_worldbank():
    path = RAW_DIR / "worldbank_wide_latest.csv"
    if not path.exists():
        return pd.DataFrame()
    df = pd.read_csv(path)
    # 标准化列名
    df.columns = [c.replace("_value", "") for c in df.columns]
    return df


def load_mobile_os():
    path = RAW_DIR / "statcounter_mobile_os.csv"
    if not path.exists():
        return pd.DataFrame()
    df = pd.read_csv(path)
    # 最新月份的Android/iOS份额
    df["date_parsed"] = pd.to_datetime(df["date"], format="%b %Y", errors="coerce")
    latest = df.dropna(subset=["date_parsed"]).sort_values("date_parsed").groupby(["country", "series"]).last().reset_index()
    android = latest[latest["series"] == "Android"][["country", "value_pct"]].rename(columns={"value_pct": "android_pct"})
    ios = latest[latest["series"] == "iOS"][["country", "value_pct"]].rename(columns={"value_pct": "ios_pct"})
    merged = android.merge(ios, on="country", how="outer")
    merged["country_name"] = merged["country"].map(APAC_COUNTRIES)
    return merged


def load_device_type():
    path = RAW_DIR / "statcounter_device_type.csv"
    if not path.exists():
        return pd.DataFrame()
    df = pd.read_csv(path)
    df["date_parsed"] = pd.to_datetime(df["date"], format="%b %Y", errors="coerce")
    latest = df.dropna(subset=["date_parsed"]).sort_values("date_parsed").groupby(["country", "series"]).last().reset_index()
    mobile = latest[latest["series"] == "Mobile"][["country", "value_pct"]].rename(columns={"value_pct": "mobile_web_pct"})
    mobile["country_name"] = mobile["country"].map(APAC_COUNTRIES)
    return mobile


def generate_report():
    print("=== Generating APAC App Download Analysis Report ===\n")

    wb = load_worldbank()
    os_df = load_mobile_os()
    device_df = load_device_type()

    report = {}

    # ── Section 1: 市场规模排行 ──
    print("[1] Market Size Ranking...")
    if not wb.empty and "population_total" in wb.columns and "internet_users_pct" in wb.columns:
        wb["internet_users_abs"] = (wb["population_total"] * wb["internet_users_pct"] / 100).round(0)
        market_size = wb[["country_name", "population_total", "internet_users_pct",
                           "internet_users_abs", "gdp_per_capita_usd",
                           "mobile_subscriptions_per100"]].copy()
        market_size = market_size.sort_values("internet_users_abs", ascending=False)
        market_size.to_csv(REPORT_DIR / "01_market_size.csv", index=False)
        report["market_size_top5"] = market_size.head(5)[["country_name", "internet_users_abs", "gdp_per_capita_usd"]].to_dict(orient="records")
        print(f"  Top markets by internet users: {[r['country_name'] for r in report['market_size_top5']]}")

    # ── Section 2: Android vs iOS 市场格局 ──
    print("\n[2] Android vs iOS Market Share...")
    if not os_df.empty:
        os_sorted = os_df.sort_values("android_pct", ascending=False)
        os_sorted.to_csv(REPORT_DIR / "02_android_ios_share.csv", index=False)
        report["android_dominant"] = os_sorted[os_sorted["android_pct"] > 90]["country_name"].tolist()
        report["ios_strong"] = os_sorted[os_sorted["ios_pct"] > 40]["country_name"].tolist()
        print(f"  Android dominant (>90%): {report['android_dominant']}")
        print(f"  iOS strong (>40%): {report['ios_strong']}")

    # ── Section 3: 移动网页流量占比（反映移动优先程度） ──
    print("\n[3] Mobile Web Traffic Share...")
    if not device_df.empty:
        device_sorted = device_df.sort_values("mobile_web_pct", ascending=False)
        device_sorted.to_csv(REPORT_DIR / "03_mobile_web_traffic.csv", index=False)
        report["mobile_first_markets"] = device_sorted[device_sorted["mobile_web_pct"] > 70]["country_name"].tolist()
        print(f"  Mobile-first markets (>70% mobile web): {report['mobile_first_markets']}")

    # ── Section 4: 综合评分（下载潜力指数） ──
    print("\n[4] Download Potential Index...")
    if not wb.empty and not os_df.empty:
        score_df = wb[["country_code", "country_name", "internet_users_pct",
                        "mobile_subscriptions_per100", "gdp_per_capita_usd",
                        "population_total"]].copy()
        score_df = score_df.merge(
            os_df[["country", "android_pct"]].rename(columns={"country": "country_code"}),
            on="country_code", how="left"
        )
        # 标准化评分（0-100）
        for col in ["internet_users_pct", "mobile_subscriptions_per100", "android_pct"]:
            if col in score_df.columns:
                col_min = score_df[col].min()
                col_max = score_df[col].max()
                if col_max > col_min:
                    score_df[f"{col}_score"] = (score_df[col] - col_min) / (col_max - col_min) * 100

        # GDP倒数作为增长潜力（低GDP = 高增长空间）
        if "gdp_per_capita_usd" in score_df.columns:
            col = score_df["gdp_per_capita_usd"]
            score_df["gdp_growth_potential_score"] = (1 - (col - col.min()) / (col.max() - col.min())) * 100

        score_cols = [c for c in score_df.columns if c.endswith("_score")]
        if score_cols:
            score_df["download_potential_index"] = score_df[score_cols].mean(axis=1).round(1)
            score_df = score_df.sort_values("download_potential_index", ascending=False)
            score_df.to_csv(REPORT_DIR / "04_download_potential_index.csv", index=False)
            top = score_df[["country_name", "download_potential_index"]].head(10)
            report["top_opportunity_markets"] = top.to_dict(orient="records")
            print(f"  Top opportunity markets:")
            for r in report["top_opportunity_markets"]:
                print(f"    {r['country_name']}: {r['download_potential_index']}")

    # ── Section 5: 数据摘要文件 ──
    summary = {
        "data_sources": {
            "world_bank": {
                "description": "宏观经济与互联网指标",
                "indicators": ["internet_users_pct", "mobile_subscriptions_per100",
                               "gdp_per_capita_usd", "population_total", "broadband_per100"],
                "years": "2015-2023",
                "markets": 14,
                "file": "raw/worldbank_long.csv"
            },
            "statcounter": {
                "description": "移动OS/设备/浏览器市场份额",
                "metrics": ["Android vs iOS share", "Mobile vs Desktop traffic", "Mobile browser distribution"],
                "period": "Jan 2023 - Jan 2025",
                "markets": 13,
                "files": ["raw/statcounter_mobile_os.csv", "raw/statcounter_device_type.csv",
                          "raw/statcounter_mobile_browser.csv"]
            },
            "google_trends": {
                "description": "App品类搜索趋势（需浏览器环境）",
                "status": "429 rate-limited in server env - run manually via browser",
                "alternative": "https://trends.google.com/trends/explore?geo=IN&q=mobile+game"
            }
        },
        "key_findings": report,
        "next_steps": [
            "补充 Sensor Tower / data.ai 免费tier下载量数据",
            "爬取 Google Play Store 各国Top Charts排行榜（免费公开）",
            "收集 GSMA Intelligence 免费报告PDF中的数据",
            "整合 App Annie State of Mobile 年度报告数据",
        ]
    }

    with open(REPORT_DIR / "00_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2, default=str)

    print(f"\n[DONE] Reports saved to: {REPORT_DIR}")
    print("\nFiles generated:")
    for f in sorted(REPORT_DIR.iterdir()):
        size = f.stat().st_size
        print(f"  {f.name} ({size:,} bytes)")


if __name__ == "__main__":
    generate_report()
