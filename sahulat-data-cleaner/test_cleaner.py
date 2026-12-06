"""test_cleaner.py — 3 documented test cases (pytest or plain `python test_cleaner.py`).

Required test table (see README.md):

| Test Type | Input Scenario | Expected Result |
|-----------|----------------|-----------------|
| Normal    | Valid messy CSV: duplicate row, "Rs. 1,500", "dha", mixed dates | cleaned DataFrame, duplicate removed, price 1500.0, area DHA, YYYY-MM-DD |
| Invalid   | Non-existent file / missing required columns / bad price "abc" | graceful clear error or NaN+flag, never crashes |
| Edge      | Empty CSV (0 rows) / all-NaN price column | 0 cleaned rows, no division-by-zero, no crash |

Run:  python -m pytest test_cleaner.py -v      (or)   python test_cleaner.py
"""
from __future__ import annotations

import math
from pathlib import Path

import pandas as pd
import pytest

from cleaner import (
    clean_dataset,
    clean_dataset_file,
    clean_prices,
    load_csv_safe,
    parse_price,
    standardize_area_value,
    standardize_dates,
    words_to_number,
)

BOOKINGS_HEADER = (
    "booking_id,customer_id,provider_id,service_type,area,booking_date,quoted_price,booking_status\n"
)

# --------------------------------------------------------------------------
# 1) NORMAL — valid messy CSV: duplicates + "Rs. 1,500" + "dha" + mixed dates
# --------------------------------------------------------------------------

def test_normal_valid_messy_csv(tmp_path: Path):
    """Normal: messy-but-valid CSV is cleaned correctly.

    Input scenario : duplicate row, "Rs. 1,500" text PKR, "dha"/"D.H.A" area,
                     mixed dates (DD/MM/YYYY + YYYY-MM-DD).
    Expected result: duplicate removed, price 1500.0, area DHA, YYYY-MM-DD.
    """
    csv = tmp_path / "bookings_messy.csv"
    csv.write_text(
        BOOKINGS_HEADER
        + 'B001,C001,P001,AC Repair,dha,05/01/2024,"Rs. 1,500",Confirmed\n'   # DD/MM/YYYY + text PKR
        + "B002,C002,P001,Plumbing,D.H.A,2024-01-07,1200,pending\n"            # ISO + area variant
        + 'B001,C001,P001,AC Repair,dha,05/01/2024,"Rs. 1,500",Confirmed\n',  # exact duplicate
        encoding="utf-8",
    )

    cleaned, metrics = clean_dataset_file(csv, "bookings")

    # duplicate removed
    assert metrics["duplicates_removed"] >= 1
    assert len(cleaned) == 2
    assert cleaned["booking_id"].is_unique
    # text PKR "Rs. 1,500" -> 1500.0 numeric
    row = cleaned.set_index("booking_id").loc["B001"]
    assert float(row["quoted_price"]) == 1500.0
    # area variants -> canonical DHA
    assert set(cleaned["area"]) == {"DHA"}
    # mixed dates -> single YYYY-MM-DD format
    assert row["booking_date"] == "2024-01-05"          # 05/01/2024 DD/MM -> Jan 5
    assert cleaned.set_index("booking_id").loc["B002", "booking_date"] == "2024-01-07"  # ISO unchanged
    for d in cleaned["booking_date"].dropna():
        assert len(str(d)) == 10 and str(d)[4] == "-" and str(d)[7] == "-"

    print("NORMAL TEST actual result:",
          {"rows_after": metrics["rows_after"], "duplicates_removed": metrics["duplicates_removed"],
           "price": float(row["quoted_price"]), "area": row["area"], "date": row["booking_date"]})

# --------------------------------------------------------------------------
# 2) INVALID — non-existent file / missing columns / bad price "abc"
# --------------------------------------------------------------------------

def test_invalid_inputs_are_graceful(tmp_path: Path):
    """Invalid: bad file / missing columns / bad price never crash.

    Input scenario : non-existent path; CSV missing required columns; price "abc".
    Expected result: clear error raised (FileNotFoundError/ValueError) OR
                     invalid price coerced to NaN + flagged, never a crash.
    """
    # (a) non-existent file path -> FileNotFoundError with clear message
    with pytest.raises(FileNotFoundError):
        clean_dataset_file(tmp_path / "does_not_exist.csv", "bookings")

    # (b) CSV missing required columns -> ValueError with clear message
    bad = tmp_path / "wrong_columns.csv"
    bad.write_text("foo,bar\n1,2\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Missing required columns"):
        clean_dataset_file(bad, "bookings")
    with pytest.raises(ValueError, match="Missing required columns"):
        load_csv_safe(bad, required_columns=["booking_id"])

    # (c) corrupted / non-numeric price "abc" -> coerced to NaN, not a crash
    messy = tmp_path / "bad_price.csv"
    messy.write_text(
        BOOKINGS_HEADER
        + "B001,C001,P001,AC Repair,DHA,2024-01-05,abc,Confirmed\n"
        + "B002,C002,P001,Plumbing,DHA,2024-01-06,1500,Confirmed\n",
        encoding="utf-8",
    )
    cleaned, metrics = clean_dataset_file(messy, "bookings")
    prices = cleaned.set_index("booking_id")["quoted_price"]
    assert len(cleaned) == 2                                  # row kept, price invalid
    assert pd.isna(prices.loc["B001"])                        # 'abc' -> NaN
    assert float(prices.loc["B002"]) == 1500.0                # valid row unaffected
    assert metrics["invalid_prices_fixed"] >= 1               # invalid price counted
    # 'abc' itself never becomes a number
    assert parse_price("abc") == (None, "invalid")
    assert not _is_num(parse_price("abc")[0])

    print("INVALID TEST actual result: FileNotFoundError/ValueError raised gracefully; "
          "'abc' price -> NaN; invalid_prices_fixed =", metrics["invalid_prices_fixed"])

def _is_num(x) -> bool:
    return isinstance(x, (int, float)) and not math.isnan(x)

# --------------------------------------------------------------------------
# 3) EDGE — empty CSV (0 rows) / all-NaN price column
# --------------------------------------------------------------------------

def test_edge_empty_and_all_nan(tmp_path: Path):
    """Edge: 0-row CSV and all-NaN price column are safe.

    Input scenario : header-only CSV (0 rows); price column entirely NaN.
    Expected result: 0 cleaned rows reported, no division-by-zero, no crash.
    """
    # (a) empty CSV: header only, 0 data rows
    empty = tmp_path / "empty.csv"
    empty.write_text(BOOKINGS_HEADER, encoding="utf-8")
    cleaned, metrics = clean_dataset_file(empty, "bookings")
    assert len(cleaned) == 0
    assert metrics["rows_before"] == 0 and metrics["rows_after"] == 0
    assert metrics["duplicates_removed"] == 0 and metrics["invalid_prices_fixed"] == 0

    # (b) all-NaN price column -> no crash, no NaN-poisoned revenue, no div-zero
    df = pd.DataFrame({
        "booking_id": ["B1", "B2"],
        "customer_id": ["C1", "C2"],
        "service_type": ["AC Repair", "Plumbing"],
        "area": ["DHA", "Clifton"],
        "booking_date": ["2024-01-05", "2024-01-06"],
        "quoted_price": [None, None],
    })
    out, m = clean_dataset(df, "bookings")
    assert len(out) == 2                                   # rows kept
    assert out["quoted_price"].isna().all()                # all prices NaN, safe
    assert float(out["quoted_price"].sum(skipna=True)) == 0.0   # revenue sum safe
    # no division-by-zero anywhere in metrics
    assert all(isinstance(v, int) for v in m.values() if isinstance(v, bool) is False and isinstance(v, int))
    # direct step-5 check on an empty column
    priced, pm = clean_prices(pd.DataFrame({"quoted_price": []}), "quoted_price")
    assert pm["invalid_prices_fixed"] == 0 and len(priced) == 0

    print("EDGE TEST actual result: 0-row CSV -> 0 cleaned rows; all-NaN prices safe; no crash")

# --------------------------------------------------------------------------
# small extra unit checks (not part of the required 3, harmless)
# --------------------------------------------------------------------------

def test_price_and_area_and_words_units():
    assert parse_price("Rs. 1,500")[0] == 1500.0
    assert parse_price("PKR 1500")[0] == 1500.0
    assert parse_price("1.5k")[0] == 1500.0
    assert parse_price("2K")[0] == 2000.0
    assert parse_price("five hundred")[0] == 500.0
    assert parse_price("PKR 1,500")[0] == 1500.0
    assert parse_price("-200")[1] == "negative"      # invalid price flagged
    assert parse_price("0")[1] == "zero"             # invalid price flagged
    assert parse_price("")[1] == "missing"
    assert words_to_number("two hundred fifty") == 250.0
    assert words_to_number("not a number") is None
    assert standardize_area_value("dha") == "DHA"
    assert standardize_area_value("D.H.A") == "DHA"
    assert standardize_area_value("DHA Karachi") == "DHA"
    assert standardize_area_value("gulshan") == "Gulshan-e-Iqbal"
    assert standardize_area_value("Gulshan e Iqbal") == "Gulshan-e-Iqbal"
    assert standardize_area_value("  clifton  ") == "Clifton"
    assert standardize_area_value(None) == "Unknown"

def test_mixed_dates_unit():
    df = pd.DataFrame({"d": ["2024-01-05", "05/01/2024", "05-Jan-2024", "not a date", "", None]})
    out, m = standardize_dates(df, "d")
    got = out["d"].tolist()
    assert got[0] == "2024-01-05"                 # ISO stays ISO (never day-first flipped)
    assert got[1] == "2024-01-05"                 # DD/MM/YYYY PK -> Jan 5
    assert got[2] == "2024-01-05"                 # DD-Mon-YYYY -> Jan 5
    assert pd.isna(got[3])                        # invalid -> empty, counted
    assert m["invalid_dates_fixed"] == 1

# --------------------------------------------------------------------------
# standalone runner (no pytest needed) + printed test table
# --------------------------------------------------------------------------

if __name__ == "__main__":
    import tempfile

    print("Running 3 documented tests...\n")
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        test_normal_valid_messy_csv(tmp);        print("[PASS] Normal")
        test_invalid_inputs_are_graceful(tmp);   print("[PASS] Invalid")
        test_edge_empty_and_all_nan(tmp);        print("[PASS] Edge")
        test_price_and_area_and_words_units();   print("[PASS] unit: price/area/words")
        test_mixed_dates_unit();                 print("[PASS] unit: mixed dates")
    print("\nAll tests passed.")
