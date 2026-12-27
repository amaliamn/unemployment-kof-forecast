"""Paths, settings and functions for all stages of the project.

Authorship: The code in this file was written with the help of Claude (Anthropic), an AI assistant, following my instructions. Declared in the paper's appendix.
"""

import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
CLEAN = ROOT / "data" / "clean"      # Cleaned data, built by 02_clean


# SECO uses French canton names. They are mapped to the official codes and
# FSO canton numbers (1 = Zurich ... 26 = Jura, 0 = Switzerland).
CANTONS = {
    "Total": ("CH", 0),
    "Zurich": ("ZH", 1), "Berne": ("BE", 2), "Lucerne": ("LU", 3),
    "Uri": ("UR", 4), "Schwytz": ("SZ", 5), "Obwald": ("OW", 6),
    "Nidwald": ("NW", 7), "Glaris": ("GL", 8), "Zoug": ("ZG", 9),
    "Fribourg": ("FR", 10), "Soleure": ("SO", 11), "Bâle-Ville": ("BS", 12),
    "Bâle-Campagne": ("BL", 13), "Schaffhouse": ("SH", 14),
    "Appenzell Rh.-Ext.": ("AR", 15), "Appenzell Rh.-Int.": ("AI", 16),
    "Saint-Gall": ("SG", 17), "Grisons": ("GR", 18), "Argovie": ("AG", 19),
    "Thurgovie": ("TG", 20), "Tessin": ("TI", 21), "Vaud": ("VD", 22),
    "Valais": ("VS", 23), "Neuchâtel": ("NE", 24), "Genève": ("GE", 25),
    "Jura": ("JU", 26),
}


def _strip_footnote(text):
    """'Berne 4)' -> 'Berne', '2026-01 3)' -> '2026-01'."""
    return re.sub(r"\s*\d+\)\s*$", "", str(text)).strip()


def read_seco_sheet(sheet):
    """Turn one yearly SECO sheet into a long table: canton, date, rate.

    Layout of every sheet: row 4 holds the months (YYYY-MM), column 0 the
    canton or region names. Regional subtotals (e.g. 'Région lémanique')
    and the quality column ('CV', from 2010) are dropped.
    """
    header = [_strip_footnote(h) for h in sheet.iloc[4]]
    month_cols = [j for j, h in enumerate(header)
                  if re.fullmatch(r"\d{4}-\d{2}", h)]

    rows = []
    for i in range(len(sheet)):
        name = sheet.iat[i, 0]
        if not isinstance(name, str):
            continue
        name = _strip_footnote(name)
        if name not in CANTONS:          # Regional subtotal or footnote
            continue
        code, _ = CANTONS[name]
        for j in month_cols:
            rate = pd.to_numeric(sheet.iat[i, j], errors="coerce")
            if pd.notna(rate):
                rows.append((code, header[j], float(rate)))

    out = pd.DataFrame(rows, columns=["canton", "month", "rate"])
    out["date"] = pd.to_datetime(out["month"] + "-01")
    return out.drop(columns="month")


def read_seco(path=RAW / "seco_unemployment_canton_monthly.xlsx", first_year=1990):
    """Read all yearly sheets from first_year on into one long table."""
    sheets = pd.read_excel(path, sheet_name=None, header=None)
    parts = [read_seco_sheet(df) for name, df in sheets.items()
             if int(name) >= first_year]
    seco = pd.concat(parts, ignore_index=True)
    return seco.sort_values(["canton", "date"]).reset_index(drop=True)


def read_kof(path=RAW / "kof_barometer_monthly.csv"):
    """Read the KOF Barometer: one row per month, columns date and kof."""
    kof = pd.read_csv(path)
    kof = kof.rename(columns={"ch.kof.barometer": "kof"})
    kof["date"] = pd.to_datetime(kof["date"]).dt.to_period("M").dt.to_timestamp()
    return kof[["date", "kof"]]


# The STATENT file writes each canton in its own language(s), in FSO canton-number order
STATENT_CANTONS = {
    "Schweiz": "CH", "Zürich": "ZH", "Bern / Berne": "BE", "Luzern": "LU",
    "Uri": "UR", "Schwyz": "SZ", "Obwalden": "OW", "Nidwalden": "NW",
    "Glarus": "GL", "Zug": "ZG", "Fribourg / Freiburg": "FR",
    "Solothurn": "SO", "Basel-Stadt": "BS", "Basel-Landschaft": "BL",
    "Schaffhausen": "SH", "Appenzell Ausserrhoden": "AR",
    "Appenzell Innerrhoden": "AI", "St. Gallen": "SG",
    "Graubünden / Grigioni / Grischun": "GR", "Aargau": "AG",
    "Thurgau": "TG", "Ticino": "TI", "Vaud": "VD", "Valais / Wallis": "VS",
    "Neuchâtel": "NE", "Genève": "GE", "Jura": "JU",
}
NUMBER_TO_CODE = {num: code for code, num in CANTONS.values()}


def read_statent(year, path=RAW / "fso_statent_jobs_canton_annual.px"):
    """Number of jobs per canton in one year, in total and in manufacturing (FSO STATENT).

    The file is in German. It counts jobs ("Beschäftigte") by year ("Jahr"), canton
    ("Kanton") and industry ("Wirtschaftsart"). Industries have 6-digit codes, and
    manufacturing is every code starting with 10 to 33 (the official definition).
    """
    from pyaxis import pyaxis  # Only needed here

    df = pyaxis.parse(str(path), encoding="ISO-8859-15")["DATA"]
    assert "Beschäftigte" in set(df["Beobachtungseinheit"]), \
        f"jobs category not found: {df['Beobachtungseinheit'].unique()}"
    df = df[(df["Jahr"] == str(year)) & (df["Beobachtungseinheit"] == "Beschäftigte")].copy()
    df["jobs"] = pd.to_numeric(df["DATA"], errors="coerce").fillna(0)
    df["canton"] = df["Kanton"].map(STATENT_CANTONS)
    assert df["canton"].notna().all(), "unknown canton name in STATENT file"

    code = df["Wirtschaftsart"].str[:6]
    is_detail = code.str.fullmatch(r"\d{6}")
    division = pd.to_numeric(code.where(is_detail).str[:2], errors="coerce")

    total = df[df["Wirtschaftsart"] == "Wirtschaftsart - Total"].set_index("canton")["jobs"]
    assert (total > 0).all(), "a canton total is missing or suppressed in the STATENT file"
    detail_sum = df[is_detail].groupby("canton")["jobs"].sum()
    manufacturing = df[is_detail & division.between(10, 33)].groupby("canton")["jobs"].sum()

    # The FSO hides small cells, so the detailed types add up to slightly less than the total
    coverage = detail_sum.reindex(total.index) / total
    assert coverage.between(0.9, 1.01).all(), \
        f"detailed economic types cover too little of the total:\n{coverage.sort_values().head()}"
    return pd.DataFrame({"jobs": total,
                         "detail_jobs": detail_sum.reindex(total.index),
                         "manufacturing_jobs": manufacturing.reindex(total.index).fillna(0),
                         "detail_coverage": coverage})


def read_cross_border(path=RAW / "fso_cross_border_commuters_canton_quarterly.csv"):
    """Cross-border commuters (totals) by canton and quarter."""
    cb = pd.read_csv(path, dtype={"WORK_CANTON": str})
    cb = cb[cb["WORK_CANTON"] != "_T"]
    cb["canton"] = cb["WORK_CANTON"].astype(int).map(NUMBER_TO_CODE)
    cb["year"] = cb["TIME_PERIOD"].str[:4].astype(int)
    return cb[["canton", "TIME_PERIOD", "year", "OBS_VALUE"]].rename(
        columns={"OBS_VALUE": "commuters", "TIME_PERIOD": "quarter"})


FIRST_ORIGIN = pd.Timestamp("1991-12-01")   # First forecast month with a full 12-month history of every input
                                            # (KOF starts Jan 1991), used by stages 2, 3 and 4
# Chronological split on the target month (about 70 / 10 / 20 percent)
TRAIN_END = pd.Timestamp("2015-12-01")   # Train: target months up to Dec 2015
VALID_END = pd.Timestamp("2018-12-01")   # Validation: 2016 - 2018
                                         # Test: Jan 2019 - May 2026
RESULTS = ROOT / "results"
HORIZONS = [1, 3, 6]                              # Months ahead
MAIN_MODELS = ["linear", "random forest", "LSTM"]   # The three main models (the checks are named where they are used)
# Canton characteristics used to ask where the Barometer helps
CHARACTERISTICS = ["cross_border_share", "manufacturing_share", "seasonality", "size"]
FIGURES = ROOT / "figures"      # Figures and table rows for the paper (supporting/: numbers in its text)


def split_of(target_month):
    """Label each row 'train', 'valid' or 'test' by its target month."""
    return pd.Series(
        pd.cut(target_month, [pd.Timestamp.min, TRAIN_END, VALID_END, pd.Timestamp.max],
               labels=["train", "valid", "test"]).astype(str),
        index=target_month.index)


def fit_rows(panel, h, end):
    """Rows used for fitting, the same for every model and stage.

    - for h > 1, the last h - 1 target months are left out, so targets do not overlap the next period
    - rows that include a SECO base switch (a new labour-force figure behind the rate) are left out
    - rows start in FIRST_ORIGIN, the first month with a full 12-month history
    """
    gap = pd.DateOffset(months=h - 1)
    return ((panel["target_month"] <= end - gap)
            & (panel["base_change_window"] == 0)
            & (panel["origin_month"] >= FIRST_ORIGIN))
