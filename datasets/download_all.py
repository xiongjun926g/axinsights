"""
Master script — download all APAC Google Play analysis datasets.

Usage:
    python download_all.py [--skip-kaggle] [--skip-trends]

Flags:
    --skip-kaggle   Skip Kaggle datasets (requires credentials)
    --skip-trends   Skip Google Trends (requires internet, rate-limited)
"""

import argparse
import sys
import traceback


def run(name: str, fn) -> bool:
    print(f"\n{'='*60}")
    print(f"  {name}")
    print(f"{'='*60}")
    try:
        fn()
        print(f"[OK] {name} completed.")
        return True
    except Exception:
        print(f"[FAIL] {name} failed:")
        traceback.print_exc()
        return False


def main() -> None:
    parser = argparse.ArgumentParser(description="Download APAC app analysis datasets")
    parser.add_argument("--skip-kaggle", action="store_true", help="Skip Kaggle downloads")
    parser.add_argument("--skip-trends", action="store_true", help="Skip Google Trends")
    args = parser.parse_args()

    results: dict[str, bool] = {}

    # World Bank — no auth needed
    from download_worldbank import main as wb_main  # noqa: PLC0415
    results["World Bank (APAC indicators)"] = run("World Bank (APAC indicators)", wb_main)

    # ITU / GSMA — no auth needed
    from download_gsma import main as gsma_main  # noqa: PLC0415
    results["ITU Mobile Data"] = run("ITU Mobile Data", gsma_main)

    # Google Trends — no auth, but rate-limited
    if not args.skip_trends:
        from download_trends import main as trends_main  # noqa: PLC0415
        results["Google Trends (APAC)"] = run("Google Trends (APAC)", trends_main)
    else:
        print("\n[SKIP] Google Trends")

    # Kaggle — requires credentials
    if not args.skip_kaggle:
        from download_kaggle import main as kaggle_main  # noqa: PLC0415
        results["Kaggle: Google Play Store datasets"] = run(
            "Kaggle: Google Play Store datasets", kaggle_main
        )
    else:
        print("\n[SKIP] Kaggle datasets")

    # Summary
    print(f"\n{'='*60}")
    print("  SUMMARY")
    print(f"{'='*60}")
    for name, ok in results.items():
        status = "OK  " if ok else "FAIL"
        print(f"  [{status}] {name}")

    failures = [n for n, ok in results.items() if not ok]
    if failures:
        print(f"\n{len(failures)} source(s) failed. Check logs above.")
        sys.exit(1)
    else:
        print("\nAll datasets downloaded successfully.")
        print("Files saved to: ./raw/")


if __name__ == "__main__":
    main()
