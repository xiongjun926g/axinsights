# APAC Google Play — Dataset Downloader

用于下载分析 APAC 地区 Google Play 应用下载量决定因素的公开数据集。

## 数据源

| 脚本 | 数据源 | 需要认证 | 输出文件 |
|------|--------|----------|----------|
| `download_worldbank.py` | World Bank Open Data API | 无 | `raw/worldbank_apac.csv` |
| `download_gsma.py` | ITU ICT-Eye API | 无 | `raw/itu_mobile_apac.csv` |
| `download_trends.py` | Google Trends (pytrends) | 无（限速） | `raw/google_trends_apac.csv` |
| `download_kaggle.py` | Kaggle Datasets | 需要 API Key | `raw/lava18_google-play-store-apps/` `raw/gauthamp10_google-playstore-apps/` |

## 快速开始

```bash
# 1. 安装依赖
cd datasets
pip install -r requirements.txt

# 2. 下载全部数据（跳过 Kaggle）
python download_all.py --skip-kaggle

# 3. 包含 Kaggle 数据（需先配置 API Key）
export KAGGLE_USERNAME=your_username
export KAGGLE_KEY=your_api_key
python download_all.py
```

## Kaggle API Key 配置

1. 访问 https://www.kaggle.com/settings → API → Create New Token
2. 下载 `kaggle.json`，放到 `~/.kaggle/kaggle.json`
3. 或设置环境变量：
   ```bash
   export KAGGLE_USERNAME=your_username
   export KAGGLE_KEY=your_api_key_here
   ```

## 变量说明

### World Bank (`worldbank_apac.csv`)

| 字段 | 说明 |
|------|------|
| `economy` | 国家 ISO-3 代码 |
| `year` | 年份 |
| `internet_users_pct` | 互联网用户占比 (%) |
| `mobile_subs_per100` | 每百人移动订阅数 |
| `gdp_per_capita_usd` | 人均 GDP（美元） |
| `population` | 总人口 |
| `broadband_per100` | 每百人宽带订阅数 |

### ITU Mobile (`itu_mobile_apac.csv`)

| 字段 | 说明 |
|------|------|
| `mobile_broadband_subscriptions_per100` | 移动宽带普及率 |
| `smartphone_subscriptions_per100` | 智能手机普及率 |
| `mobile_internet_users_pct` | 移动互联网用户比例 |

### Google Trends (`google_trends_apac.csv`)

各国主要 App 品类的搜索热度指数（相对值 0-100）：
- 手游、外卖、电商、金融科技、流媒体、出行

### Kaggle Google Play Store

`lava18/google-play-store-apps`（~10k apps）:
- App 名、分类、评分、评论数、安装量估计、大小、价格、内容分级、更新日期

`gauthamp10/google-playstore-apps`（~2M apps, 2021）:
- 更大规模，包含 APAC 开发者的 App

## 覆盖国家

澳大利亚、孟加拉国、印度、印度尼西亚、日本、韩国、马来西亚、缅甸、新西兰、巴基斯坦、菲律宾、新加坡、斯里兰卡、台湾、泰国、越南
