"""Stage 1: Obtain the data.

Authorship: The code in this file was written with the help of Claude (Anthropic), an AI assistant, following my instructions. Declared in the paper's appendix.

- The KOF Economic Barometer used in the paper is committed in data/raw/ (open use, source required). By default the script uses that copy, so the results do not depend on the KOF data service being available.
- With --download it fetches the Barometer again from the KOF data service. KOF revises the Barometer over time, so it asks for one fixed version (a "vintage", KOF_VINTAGE below).
- Checks that the committed raw files (KOF, SECO and FSO) are present.

Run from anywhere: python code/01_get_data.py (or add --download)
"""

import sys

import pandas as pd

# Paths relative to the repository root (defined once, in helpers.py)
from helpers import ROOT, RAW

# The KOF vintage: the version published on or before this date (valid_on in the KOF API).
# Changing it changes the results.
KOF_VINTAGE = "2026-11-06"

# KOF Time Series Database API v2.
# The barometer is a public series, so no account or API key is needed.
KOF_URL = (
    "https://tsdb-api.kof.ethz.ch/v2/ts"
    "?keys=ch.kof.barometer&mime=csv&access_type=public"
    f"&valid_on={KOF_VINTAGE}"
)
KOF_FILE = RAW / "kof_barometer_monthly.csv"
KOF_DATE_FILE = RAW / "kof_barometer_download_date.txt"   # Holds the vintage date

COMMITTED_FILES = [
    "kof_barometer_monthly.csv",
    "kof_barometer_download_date.txt",
    "seco_unemployment_canton_monthly.xlsx",
    "fso_cross_border_commuters_canton_quarterly.csv",
    "fso_statent_jobs_canton_annual.px",
]


def download_kof():
    """Download the KOF Barometer vintage and save it, with the vintage date."""
    print(f"Downloading KOF Economic Barometer, vintage {KOF_VINTAGE} ...")
    try:
        kof = pd.read_csv(KOF_URL)
    except Exception as err:
        # No internet (e.g. a blocked workspace): fall back to a local copy
        if KOF_FILE.exists():
            print(f"  download failed ({err}),")
            print(f"  using the existing local copy {KOF_FILE.relative_to(ROOT)}")
            if KOF_DATE_FILE.exists():
                print(f"  vintage of the local copy: {KOF_DATE_FILE.read_text().strip()}")
            return
        sys.exit(
            f"KOF download failed: {err}\n"
            f"Either connect to the internet, or download the CSV from\n"
            f"{KOF_URL}\nand save it as {KOF_FILE.relative_to(ROOT)}."
        )

    # Stop if the server returned something other than the expected series
    expected = {"date", "ch.kof.barometer"}
    if not expected.issubset(kof.columns):
        sys.exit(f"Unexpected KOF columns {list(kof.columns)}, expected {sorted(expected)}.")

    RAW.mkdir(parents=True, exist_ok=True)
    kof.to_csv(KOF_FILE, index=False)
    KOF_DATE_FILE.write_text(KOF_VINTAGE + "\n")

    print(f"  saved {KOF_FILE.relative_to(ROOT)}: "
          f"{len(kof)} rows, columns {list(kof.columns)}")
    print(f"  first row: {kof.iloc[0].to_dict()}")
    print(f"  last row:  {kof.iloc[-1].to_dict()}")


def check_committed_files():
    """Stop with a clear message if a committed raw file is missing."""
    print("Checking committed raw files ...")
    missing = [name for name in COMMITTED_FILES if not (RAW / name).exists()]
    for name in COMMITTED_FILES:
        status = "missing" if name in missing else "ok"
        print(f"  {status:8s} data/raw/{name}")
    if missing:
        sys.exit("Some raw files are missing. See the Data section of the README.")


def use_committed_kof():
    """Use the KOF file committed in data/raw/ (the one the paper's results use)."""
    kof = pd.read_csv(KOF_FILE)
    vintage = KOF_DATE_FILE.read_text().strip() if KOF_DATE_FILE.exists() else "unknown"
    print(f"Using the committed KOF Barometer {KOF_FILE.relative_to(ROOT)} (vintage {vintage}): "
          f"{len(kof)} rows, {kof.iloc[0]['date']} to {kof.iloc[-1]['date']}")
    print("  (run with --download to fetch it again from the KOF data service)")


if __name__ == "__main__":
    if KOF_FILE.exists() and "--download" not in sys.argv:
        use_committed_kof()
    else:
        download_kof()
    check_committed_files()
    print("Stage 1 done.")
