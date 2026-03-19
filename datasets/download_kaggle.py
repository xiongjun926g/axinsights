"""
Download Google Play Store datasets from Kaggle.

Required: Set KAGGLE_USERNAME and KAGGLE_KEY environment variables,
or place kaggle.json at ~/.kaggle/kaggle.json

Datasets downloaded:
  - lava18/google-play-store-apps     : 10k+ apps metadata (ratings, reviews, category, etc.)
  - gauthamp10/google-playstore-apps  : 2M+ apps (2021 snapshot)
"""

import os
import zipfile
from pathlib import Path

RAW_DIR = Path(__file__).parent / "raw"
RAW_DIR.mkdir(exist_ok=True)


def download_dataset(dataset_slug: str, dest_dir: Path) -> None:
    import kaggle  # noqa: PLC0415  (import after auth check)

    out_dir = dest_dir / dataset_slug.replace("/", "_")
    out_dir.mkdir(parents=True, exist_ok=True)
    print(f"[kaggle] Downloading {dataset_slug} -> {out_dir}")
    kaggle.api.dataset_download_files(dataset_slug, path=str(out_dir), unzip=True)
    print(f"[kaggle] Done: {list(out_dir.iterdir())}")


DATASETS = [
    "lava18/google-play-store-apps",       # classic dataset, ~10k apps
    "gauthamp10/google-playstore-apps",    # large dataset, ~2M apps
]


def main() -> None:
    # Validate credentials
    kaggle_json = Path.home() / ".kaggle" / "kaggle.json"
    has_env = os.getenv("KAGGLE_USERNAME") and os.getenv("KAGGLE_KEY")
    if not has_env and not kaggle_json.exists():
        raise EnvironmentError(
            "Kaggle credentials not found.\n"
            "Option 1: export KAGGLE_USERNAME=<user> KAGGLE_KEY=<key>\n"
            "Option 2: place credentials at ~/.kaggle/kaggle.json\n"
            "Get your key at: https://www.kaggle.com/settings (API section)"
        )

    for slug in DATASETS:
        try:
            download_dataset(slug, RAW_DIR)
        except Exception as exc:
            print(f"[kaggle] FAILED {slug}: {exc}")


if __name__ == "__main__":
    main()
