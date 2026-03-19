"""
Statcounter Global Stats Collector
收集APAC各国移动设备OS市场份额、设备类型分布

公开免费数据: gs.statcounter.com
解析JS响应中嵌入的JSON+XML数据
"""

import requests
import pandas as pd
import re
import json
import time
from pathlib import Path
from xml.etree import ElementTree as ET

OUTPUT_DIR = Path(__file__).parent / "raw"
OUTPUT_DIR.mkdir(exist_ok=True)

APAC_REGIONS = {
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
    "NZ": "New Zealand",
}

HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Referer": "https://gs.statcounter.com/",
}


def fetch_statcounter(stat_type: str, country: str, start: str = "202301", end: str = "202501") -> pd.DataFrame:
    """
    stat_type: mobile_os, device, mobile_browser
    country: uppercase ISO code like IN, ID
    Returns DataFrame with columns: os/category, date, value_pct, country
    """
    url = f"https://gs.statcounter.com/chart.php?{stat_type}-{country}-monthly-{start}-{end}"
    try:
        resp = requests.get(url, headers=HEADERS, timeout=20)
        if resp.status_code != 200:
            return pd.DataFrame()

        # 从JS中提取JSON对象
        match = re.search(r'var json = (\{.*?\});', resp.text, re.DOTALL)
        if not match:
            return pd.DataFrame()

        data = json.loads(match.group(1))
        xml_str = data.get("xml", "")
        if not xml_str:
            return pd.DataFrame()

        # 解析XML中的dataset/set标签
        root = ET.fromstring(xml_str)
        records = []
        for dataset in root.findall("dataset"):
            series = dataset.get("seriesName", "").replace(" (dotted)", "")
            for set_el in dataset.findall("set"):
                tool_text = set_el.get("toolText", "")
                value = set_el.get("value")
                # toolText 格式: "Android - 95.79% - Jan 2023"
                parts = tool_text.split(" - ")
                date_str = parts[-1] if len(parts) >= 3 else ""
                records.append({
                    "series": series,
                    "date": date_str,
                    "value_pct": float(value) if value else None,
                    "country": country,
                    "country_name": APAC_REGIONS.get(country, country),
                    "stat_type": stat_type,
                })

        return pd.DataFrame(records)

    except Exception as e:
        print(f"    [ERROR] {stat_type}/{country}: {e}")
        return pd.DataFrame()


def main():
    print("=== Statcounter Global Stats Collection ===")
    start, end = "202301", "202501"

    configs = [
        ("mobile_os",      "statcounter_mobile_os.csv",      "Mobile OS (Android vs iOS)"),
        ("device",         "statcounter_device_type.csv",     "Device Type (Mobile/Desktop/Tablet)"),
        ("mobile_browser", "statcounter_mobile_browser.csv",  "Mobile Browser"),
    ]

    for stat_type, filename, label in configs:
        print(f"\n[{label}]")
        dfs = []
        for code, name in APAC_REGIONS.items():
            print(f"  {name} ({code}) ...", end=" ", flush=True)
            df = fetch_statcounter(stat_type, code, start, end)
            if not df.empty:
                dfs.append(df)
                print(f"OK ({len(df)} rows)")
            else:
                print("empty")
            time.sleep(1.2)

        if dfs:
            out = pd.concat(dfs, ignore_index=True)
            out.to_csv(OUTPUT_DIR / filename, index=False)
            print(f"  => Saved {len(out)} rows to {filename}")
        else:
            print(f"  => No data collected for {label}")

    print("\n[DONE] Statcounter collection complete.")


if __name__ == "__main__":
    main()
