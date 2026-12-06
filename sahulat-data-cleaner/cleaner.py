"""cleaner.py — core cleaning functions for the Sahulat data cleaner.

Pipeline (mirrors the viva explanation, one small readable function per step):

    load_csv_safe()        Step 1a safe loading + required-column validation
    trim_whitespace()      Step 1b strip whitespace on all string cells
    handle_missing()       Step 1c drop rows missing critical IDs, fill others
    remove_duplicates()    Step 2  exact duplicates + duplicate primary IDs
    standardize_areas()    Step 3  casing/spacing + typo dictionary -> canonical
    standardize_dates()    Step 4  mixed formats -> coerce + YYYY-MM-DD output
    clean_prices()         Step 5  PKR text/symbol/word cleaning -> numeric
    clean_dataset()                run all steps + compute before/after metrics
    quality_report()               count messy issues (duplicates/missing/...)
    clean_all()                    clean the 3 Sahulat datasets + summary CSV

Everything is defensive: invalid values are coerced, counted and never crash.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Iterable

import pandas as pd

# --------------------------------------------------------------------------
# Configuration
# --------------------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
RAW_DIR = BASE_DIR / "data" / "raw"
CLEANED_DIR = BASE_DIR / "data" / "cleaned"
CHARTS_DIR = BASE_DIR / "charts"

# Cells whose trimmed lowercase form means "missing".
MISSING_TOKENS = {"", "nan", "none", "null", "n/a", "na", "nil", "nill", "n.a.", "-", "?"}

# Common Karachi/Sahulat area spelling variants -> canonical names.
# Keys are normalized with _norm_area_key() (lowercase, punctuation/space-free).
AREA_MAP: dict[str, str] = {
    # DHA
    "dha": "DHA",
    "dhakarachi": "DHA",
    "dhae": "DHA",
    "defence": "DHA",
    "defencehousingauthority": "DHA",
    "defencehousingsociety": "DHA",
    # Gulshan-e-Iqbal
    "gulshan": "Gulshan-e-Iqbal",
    "gulshaneiqbal": "Gulshan-e-Iqbal",
    "gulshane": "Gulshan-e-Iqbal",
    "gulshaneiqbai": "Gulshan-e-Iqbal",
    "gulshaneiqbalblock": "Gulshan-e-Iqbal",
    "gulshaniqbal": "Gulshan-e-Iqbal",
    "gulshaneibal": "Gulshan-e-Iqbal",
    # Clifton
    "clifton": "Clifton",
    "cliftonblock": "Clifton",
    "cliftonblock5": "Clifton",
    "cliftonblock4": "Clifton",
    "cliftonblock3": "Clifton",
    "cliftonblock2": "Clifton",
    "cliftonblock1": "Clifton",
    # Saddar
    "saddar": "Saddar",
    "sadar": "Saddar",
    "saddarkarachi": "Saddar",
    # Gulberg
    "gulberg": "Gulberg",
    "gulburg": "Gulberg",
    "gulbergkarachi": "Gulberg",
    # misc common areas
    "f7": "F-7",
    "f8": "F-8",
    "g9": "G-9",
    "i8": "I-8",
    "johartown": "Johar Town",
    "modeltown": "Model Town",
    "northnazimabad": "North Nazimabad",
    "bluearea": "Blue Area",
    "bahriatown": "Bahria Town",
    "korangi": "Korangi",
    "malir": "Malir",
    "pechs": "PECHS",
    "karachi": "Karachi",
    "unknown": "Unknown",
}

# Payment status variants -> canonical (not a required numbered step, cheap win).
PAYMENT_STATUS_MAP: dict[str, str] = {
    "paid": "Paid",
    "paymentreceived": "Paid",
    "complete": "Paid",
    "completed": "Paid",
    "success": "Paid",
    "successful": "Paid",
    "pending": "Pending",
    "unpaid": "Pending",
    "partial": "Pending",
    "failed": "Failed",
    "fail": "Failed",
    "declined": "Failed",
    "cancelled": "Cancelled",
    "canceled": "Cancelled",
    "refunded": "Refunded",
    "refund": "Refunded",
    "unknown": "Unknown",
}

# Per-dataset cleaning configuration for the 3 Sahulat datasets.
DATASETS: dict[str, dict[str, Any]] = {
    "bookings": {
        "file": "bookings_messy.csv",
        "id_col": "booking_id",
        "required_columns": [
            "booking_id", "customer_id", "service_type",
            "area", "booking_date", "quoted_price",
        ],
        "critical_ids": ["booking_id", "customer_id"],
        "fill_unknown": ["service_type", "area", "booking_status", "provider_id"],
        "numeric_median": [],
        "area_cols": ["area"],
        "date_cols": ["booking_date"],
        "price_cols": ["quoted_price"],
        "status_cols": {"booking_status": None},
    },
    "customers": {
        "file": "customers_messy.csv",
        "id_col": "customer_id",
        "required_columns": ["customer_id", "name", "area"],
        "critical_ids": ["customer_id"],
        "fill_unknown": ["name", "area", "city", "phone"],
        "numeric_median": [],
        "area_cols": ["area"],
        "date_cols": ["joined_date"],
        "price_cols": [],
        "status_cols": {},
    },
    "payments": {
        "file": "payments_messy.csv",
        "id_col": "payment_id",
        "required_columns": [
            "payment_id", "booking_id", "amount_pkr", "payment_status", "payment_date",
        ],
        "critical_ids": ["payment_id", "booking_id"],
        "fill_unknown": ["payment_method", "payment_status", "customer_id"],
        "numeric_median": [],
        "area_cols": [],
        "date_cols": ["payment_date"],
        "price_cols": ["amount_pkr"],
        "status_cols": {"payment_status": "payment"},
    },
}

SUMMARY_FILENAME = "summary_report.csv"

# --------------------------------------------------------------------------
# Small shared helpers
# --------------------------------------------------------------------------

def _is_missing_series(s: pd.Series) -> pd.Series:
    """Boolean mask: NaN/None OR empty-after-trim OR missing token."""
    stripped = s.astype(str).str.strip().str.lower()
    return s.isna() | stripped.isin(MISSING_TOKENS)


def _count_missing(df: pd.DataFrame) -> int:
    """Total missing cells (NaN + empty strings + missing tokens)."""
    if df.empty:
        return 0
    total = 0
    for col in df.columns:
        total += int(_is_missing_series(df[col]).sum())
    return total


def trim_whitespace(df: pd.DataFrame) -> pd.DataFrame:
    """Step 1b — trim whitespace on ALL string columns; '' -> NaN. Never mutates input."""
    df = df.copy()
    for col in df.columns:
        s = df[col]
        if pd.api.types.is_string_dtype(s.dtype) or s.dtype == object:
            trimmed = s.map(lambda x: x.strip() if isinstance(x, str) else x)
            df[col] = trimmed.mask(_is_missing_series(trimmed), other=pd.NA)
    return df

# --------------------------------------------------------------------------
# Step 1a — safe loading + inspection
# --------------------------------------------------------------------------

def load_csv_safe(
    path: str | Path,
    required_columns: Iterable[str] | None = None,
    dtype: str | None = "str",
) -> pd.DataFrame:
    """Safe CSV loading with friendly errors.

    Raises FileNotFoundError (missing file), pd.errors.EmptyDataError (empty
    file), ValueError (wrong/missing columns). Never silently returns junk.
    """
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")
    if not path.is_file():
        raise ValueError(f"Not a file: {path}")
    try:
        df = pd.read_csv(path, dtype=dtype, keep_default_na=True, na_values=list(MISSING_TOKENS))
    except pd.errors.EmptyDataError:
        raise pd.errors.EmptyDataError(f"CSV is empty (no header, no rows): {path}") from None
    except pd.errors.ParserError as exc:
        raise ValueError(f"Could not parse CSV {path}: {exc}") from exc
    if required_columns:
        missing = [c for c in required_columns if c not in df.columns]
        if missing:
            raise ValueError(
                f"Missing required columns in {path.name}: {missing}. "
                f"Found columns: {list(df.columns)}"
            )
    return df

def inspect_csv(path: str | Path) -> dict[str, Any]:
    """Step 2 — raw inspection: shape, dtypes, missing, duplicates, samples.

    Returns a JSON-friendly dict (also printable). Nothing is modified.
    """
    path = Path(path)
    raw = pd.read_csv(path)  # normal dtype inference to SHOW real dtypes
    sample_uniques: dict[str, list[str]] = {}
    for col in raw.columns:
        vals = raw[col].dropna().astype(str).str.strip()
        uniq = sorted(set(vals))[:8]
        sample_uniques[col] = uniq
    return {
        "file": path.name,
        "shape": {"rows": int(raw.shape[0]), "columns": int(raw.shape[1])},
        "dtypes": {c: str(raw[c].dtype) for c in raw.columns},
        "missing_per_column": {c: int(raw[c].isna().sum()) for c in raw.columns},
        "total_missing_cells": int(raw.isna().sum().sum()),
        "duplicate_rows": int(raw.duplicated().sum()),
        "sample_unique_values": sample_uniques,
    }

# --------------------------------------------------------------------------
# Step 1c — missing data
# --------------------------------------------------------------------------

def handle_missing(
    df: pd.DataFrame,
    id_cols: Iterable[str] = (),
    fill_unknown: Iterable[str] = (),
    numeric_median: Iterable[str] = (),
    fill_value: str = "Unknown",
) -> tuple[pd.DataFrame, dict[str, int]]:
    """Step 1c — drop rows missing CRITICAL ids; fill non-critical missing.

    fill_unknown  -> "Unknown" (or fill_value)
    numeric_median-> column median (numeric-safe, errors='coerce'; no crash if
                     the whole column is NaN — median NaN then no-op)
    Returns (df, metrics) with metrics['missing_fixed_or_dropped'].
    """
    df = df.copy()
    missing_before = _count_missing(df)
    rows_before = len(df)

    # rows missing any critical ID are dropped
    drop_mask = pd.Series(False, index=df.index)
    for col in id_cols:
        if col in df.columns:
            drop_mask |= _is_missing_series(df[col])
    rows_dropped_missing = int(drop_mask.sum())
    df = df[~drop_mask].copy()

    missing_after_drop = _count_missing(df)

    # fill non-critical text columns with "Unknown"
    for col in fill_unknown:
        if col in df.columns:
            df[col] = df[col].mask(_is_missing_series(df[col]), other=fill_value)

    # numeric median fill (safe)
    for col in numeric_median:
        if col in df.columns:
            numeric = pd.to_numeric(df[col], errors="coerce")
            med = numeric.median()
            df[col] = numeric.fillna(med) if pd.notna(med) else numeric

    missing_after = _count_missing(df)
    filled = max(0, missing_after_drop - missing_after)
    metrics = {
        "rows_dropped_missing": rows_dropped_missing,
        "missing_cells_filled": filled,
        "missing_fixed_or_dropped": rows_dropped_missing + filled,
        "rows_in": rows_before,
    }
    return df, metrics

# --------------------------------------------------------------------------
# Step 2 — duplicates
# --------------------------------------------------------------------------

def remove_duplicates(
    df: pd.DataFrame, id_col: str | None = None
) -> tuple[pd.DataFrame, dict[str, int]]:
    """Step 2 — remove exact duplicate rows AND duplicate primary IDs (keep first).

    Returns (df, {'duplicates_removed': n, 'exact_duplicates_removed': n,
                  'duplicate_ids_removed': n}).
    """
    df = df.copy()
    before = len(df)

    df = df.drop_duplicates().copy()                      # exact duplicate rows
    exact_removed = before - len(df)

    duplicate_ids_removed = 0
    if id_col and id_col in df.columns:
        not_missing = ~_is_missing_series(df[id_col])
        dup_mask = df.duplicated(subset=[id_col], keep="first") & not_missing
        duplicate_ids_removed = int(dup_mask.sum())
        df = df[~dup_mask].copy()

    return df, {
        "duplicates_removed": exact_removed + duplicate_ids_removed,
        "exact_duplicates_removed": exact_removed,
        "duplicate_ids_removed": duplicate_ids_removed,
    }

# --------------------------------------------------------------------------
# Step 3 — area names
# --------------------------------------------------------------------------

def _norm_area_key(value: Any) -> str:
    """Normalize an area string to a lookup key: lowercase, strip punctuation."""
    s = str(value).strip().casefold()
    s = re.sub(r"[.\-_,/\\]", " ", s)        # punctuation -> space
    s = re.sub(r"[^a-z0-9 ]", "", s)         # drop anything else
    s = re.sub(r"\s+", "", s)                # remove spaces -> 'dhakarachi'
    return s

def standardize_area_value(value: Any, area_map: dict[str, str] | None = None) -> str:
    """Canonicalize one area: trim, collapse spaces, title-case, map variants."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return "Unknown"
    s = str(value).strip()
    if s == "" or s.lower() in MISSING_TOKENS:
        return "Unknown"
    s = re.sub(r"\s+", " ", s)
    amap = area_map if area_map is not None else AREA_MAP
    key = _norm_area_key(s)
    if key in amap:
        return amap[key]
    if key in ("unknown",):
        return "Unknown"
    return s.title()                          # standardized casing fallback

def standardize_areas(
    df: pd.DataFrame, area_col: str, area_map: dict[str, str] | None = None
) -> pd.DataFrame:
    """Step 3 — standardize an area column in place (on a copy)."""
    df = df.copy()
    if area_col in df.columns:
        df[area_col] = df[area_col].map(lambda v: standardize_area_value(v, area_map))
    return df

# --------------------------------------------------------------------------
# Step 4 — mixed dates
# --------------------------------------------------------------------------

# Explicit formats tried per element (ambiguous numeric ones ordered by dayfirst).
_FORMATS_DAYFIRST = ["%d/%m/%Y", "%d-%m-%Y", "%m/%d/%Y", "%m-%d-%Y"]
_FORMATS_MONTHFIRST = ["%m/%d/%Y", "%m-%d-%Y", "%d/%m/%Y", "%d-%m-%Y"]
_MONTH_NAME_FORMATS = ["%d-%b-%Y", "%d %b %Y", "%d-%B-%Y", "%d %B %Y",
                       "%d-%b-%y", "%d %b %y", "%b %d %Y", "%B %d %Y", "%b %d, %Y", "%B %d, %Y"]
_TWO_DIGIT_YEAR = ["%d/%m/%y", "%m/%d/%y", "%d-%m-%y", "%m-%d-%y"]
_TIME_FORMATS = ["%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%d/%m/%Y %H:%M", "%Y/%m/%d %H:%M:%S"]

_ISO_YEAR_FIRST_RE = re.compile(r"^(\d{4})[-/](\d{1,2})[-/](\d{1,2})")

def _parse_one_date(value: Any, dayfirst: bool) -> "pd.Timestamp | Any":
    """Parse ONE date string robustly. Returns pd.NaT on anything invalid.

    ISO year-first dates (YYYY-MM-DD, YYYY/MM/DD, YYYYMMDD) are unambiguous
    and are NEVER treated as day-first. `dayfirst` only applies to genuinely
    ambiguous numeric dates (e.g. 05/01/2024). PK convention: dayfirst=True.
    """
    if value is None:
        return pd.NaT
    s = str(value).strip()
    if s == "" or s.lower() in MISSING_TOKENS:
        return pd.NaT
    # ISO year-first: unambiguous, ignore dayfirst
    m = _ISO_YEAR_FIRST_RE.match(s)
    if m:
        try:
            return pd.Timestamp(year=int(m.group(1)), month=int(m.group(2)), day=int(m.group(3)))
        except (ValueError, TypeError):
            return pd.NaT
    if re.fullmatch(r"\d{8}", s):                       # YYYYMMDD
        try:
            return pd.Timestamp(year=int(s[:4]), month=int(s[4:6]), day=int(s[6:8]))
        except (ValueError, TypeError):
            return pd.NaT
    formats = ((_FORMATS_DAYFIRST if dayfirst else _FORMATS_MONTHFIRST)
               + _MONTH_NAME_FORMATS + _TWO_DIGIT_YEAR + _TIME_FORMATS)
    for fmt in formats:
        try:
            return pd.to_datetime(s, format=fmt, errors="raise")
        except (ValueError, TypeError):
            continue
    try:                                                  # last resort single-string
        return pd.to_datetime(s, errors="coerce", dayfirst=dayfirst)
    except (ValueError, TypeError):
        return pd.NaT

def _to_datetime_mixed(series: pd.Series, dayfirst: bool) -> pd.Series:
    """Element-wise robust datetime parse; invalid/missing -> NaT. Never raises."""
    original_missing = _is_missing_series(series)
    vals: list[Any] = []
    for i, v in enumerate(series):
        if bool(original_missing.iloc[i]):
            vals.append(pd.NaT)
        else:
            ts = _parse_one_date(v, dayfirst)
            vals.append(ts if ts is not pd.NaT and not pd.isna(ts) else pd.NaT)
    return pd.to_datetime(pd.Series(vals, index=series.index), errors="coerce")

def _count_invalid_dates(series: pd.Series, dayfirst: bool) -> int:
    if series.empty:
        return 0
    original_missing = _is_missing_series(series)
    parsed = _to_datetime_mixed(series, dayfirst)
    return int((parsed.isna() & ~original_missing).sum())

def standardize_dates(
    df: pd.DataFrame,
    date_col: str,
    out_col: str | None = None,
    dayfirst: bool = True,
) -> tuple[pd.DataFrame, dict[str, int]]:
    """Step 4 — parse mixed date formats, coerce invalids, output YYYY-MM-DD.

    PK convention dayfirst=True (DD/MM/YYYY); ISO YYYY-MM-DD always works.
    Unparseable dates are NOT crashes: they become empty (NaN) and are counted
    in metrics['invalid_dates_fixed']. Missing stays missing (counted separate).
    """
    df = df.copy()
    if date_col not in df.columns:
        return df, {"invalid_dates_fixed": 0, "missing_dates": 0}
    target = out_col or date_col
    series = df[date_col]
    original_missing = _is_missing_series(series)
    parsed = _to_datetime_mixed(series, dayfirst)
    invalid = int((parsed.isna() & ~original_missing).sum())
    missing = int((parsed.isna() & original_missing).sum())
    df[target] = parsed.dt.strftime("%Y-%m-%d").mask(parsed.isna(), other=pd.NA)
    return df, {"invalid_dates_fixed": invalid, "missing_dates": missing}

# --------------------------------------------------------------------------
# Step 5 — PKR price cleaning
# --------------------------------------------------------------------------

_UNITS = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
    "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12,
    "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16, "seventeen": 17,
    "eighteen": 18, "nineteen": 19,
}
_TENS = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50,
         "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90}
_SCALES = {"hundred": 100, "thousand": 1000}

_CURRENCY_RE = re.compile(r"(pkr|rs\.?|rupees?|rupee|/-|₹)", re.IGNORECASE)
_NUM_RE = re.compile(r"[+-]?\d+(?:\.\d+)?")
_K_SUFFIX_RE = re.compile(r"([+-]?\d+(?:\.\d+)?)\s*k\b", re.IGNORECASE)

def words_to_number(text: str) -> float | None:
    """Convert simple English number words to a number. None if not word-number.

    'five hundred' -> 500, 'one thousand' -> 1000, 'two hundred fifty' -> 250.
    """
    tokens = re.findall(r"[a-z]+", text.lower())
    if not tokens:
        return None
    total = 0.0
    current = 0.0
    used = False
    for tok in tokens:
        if tok in ("and",):
            continue
        if tok in _UNITS:
            current += _UNITS[tok]; used = True
        elif tok in _TENS:
            current += _TENS[tok]; used = True
        elif tok == "hundred":
            current = (current or 1) * 100; used = True
        elif tok == "thousand":
            total += (current or 1) * 1000; current = 0.0; used = True
        else:
            return None
    if not used:
        return None
    return total + current

def parse_price(value: Any) -> tuple[float | None, str]:
    """Clean ONE price value -> (number_or_None, status).

    status in {'ok','repaired','missing','invalid','negative','zero'}.
    - strips PKR / Rs. / rupees / '/-' / '₹', commas, spaces, underscores
    - repairs '1.5k'->1500, '2K'->2000, 'five hundred'->500 (status 'repaired')
    - pd.to_numeric-style safety: unparseable -> (None,'invalid'), never raises
    - negative or zero prices are INVALID for Sahulat -> (None,...)
    - NaN / empty / missing tokens -> (None,'missing')
    """
    # already numeric
    if isinstance(value, bool):
        return None, "invalid"
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if pd.isna(value):
            return None, "missing"
        num = float(value)
    else:
        if value is None:
            return None, "missing"
        s = str(value).strip()
        if s == "" or s.lower() in MISSING_TOKENS:
            return None, "missing"
        repaired = False
        # word-number form? ('five hundred', 'two hundred fifty', ...)
        if not re.search(r"\d", s):
            w = words_to_number(s)
            if w is not None:
                num = w
                repaired = True
                return _finalize_price(num, "repaired")
            return None, "invalid"
        # currency text + separators
        cleaned = _CURRENCY_RE.sub("", s).strip()
        cleaned = cleaned.replace(",", "").replace(" ", "").replace("_", "")
        # 'k' suffix (1.5k -> 1500, 2K -> 2000)
        m = _K_SUFFIX_RE.fullmatch(cleaned)
        if m:
            return _finalize_price(float(m.group(1)) * 1000.0, "repaired")
        # plain numeric after cleaning?
        if _NUM_RE.fullmatch(cleaned):
            try:
                num = float(cleaned)
            except ValueError:
                return None, "invalid"
            return _finalize_price(num, "ok")
        return None, "invalid"
    return _finalize_price(num, "ok")

def _finalize_price(num: float, ok_status: str) -> tuple[float | None, str]:
    if pd.isna(num):
        return None, "missing"
    if num < 0:
        return None, "negative"      # invalid for revenue; flagged + NaN
    if num == 0:
        return None, "zero"          # invalid for revenue; flagged + NaN
    return float(num), ok_status

def clean_prices(
    df: pd.DataFrame, price_col: str, out_col: str | None = None
) -> tuple[pd.DataFrame, dict[str, int]]:
    """Step 5 — clean a PKR price column -> numeric (NaN-safe).

    Adds '<col>_valid' boolean flag. invalid_prices_fixed counts cells that
    were present but invalid (unparseable / negative / zero) and were turned
    into NaN. missing_prices counts cells that were simply missing.
    prices_repaired counts cells fixed (currency text, commas, k, words...).
    Revenue sums must use the cleaned numeric column (NaN excluded by pandas).
    """
    df = df.copy()
    if price_col not in df.columns:
        return df, {"invalid_prices_fixed": 0, "missing_prices": 0, "prices_repaired": 0}
    target = out_col or price_col
    parsed = df[price_col].map(parse_price)
    values = [p[0] for p in parsed]
    statuses = [p[1] for p in parsed]
    df[target] = pd.to_numeric(pd.Series(values, index=df.index), errors="coerce")
    df[f"{target}_valid"] = [s in ("ok", "repaired") for s in statuses]
    invalid = sum(1 for s in statuses if s in ("invalid", "negative", "zero"))
    missing = sum(1 for s in statuses if s == "missing")
    repaired = sum(1 for s in statuses if s == "repaired")
    return df, {
        "invalid_prices_fixed": invalid,
        "missing_prices": missing,
        "prices_repaired": repaired,
    }

# --------------------------------------------------------------------------
# Status normalization (extra, small)
# --------------------------------------------------------------------------

def standardize_status(df: pd.DataFrame, status_col: str, kind: str | None = None) -> pd.DataFrame:
    """Normalize casing/spacing on a status column; map common variants."""
    df = df.copy()
    if status_col not in df.columns:
        return df
    mapping = PAYMENT_STATUS_MAP if kind == "payment" else {}

    def _norm(v: Any) -> str:
        if v is None or (isinstance(v, float) and pd.isna(v)):
            return "Unknown"
        s = re.sub(r"\s+", " ", str(v).strip())
        if s == "" or s.lower() in MISSING_TOKENS:
            return "Unknown"
        key = re.sub(r"[^a-z0-9]", "", s.lower())
        if key in mapping:
            return mapping[key]
        return s.title()

    df[status_col] = df[status_col].map(_norm)
    return df

# --------------------------------------------------------------------------
# Quality metrics (before/after) — used by Chart 1 + summary_report.csv
# --------------------------------------------------------------------------

def quality_report(
    df: pd.DataFrame,
    id_col: str | None = None,
    price_cols: Iterable[str] = (),
    date_cols: Iterable[str] = (),
    dayfirst: bool = True,
) -> dict[str, int]:
    """Count messy issues in a dataframe (nothing is modified).

    total_issues = duplicates + missing + invalid_prices + invalid_dates.
    """
    if df is None or df.empty:
        return {"duplicates": 0, "missing": 0, "invalid_prices": 0,
                "invalid_dates": 0, "total_issues": 0, "rows": 0}
    d = trim_whitespace(df)
    duplicates = int(d.duplicated().sum())
    missing = _count_missing(d)
    invalid_prices = 0
    for c in price_cols:
        if c in d.columns:
            invalid_prices += sum(
                1 for v in d[c] if parse_price(v)[1] in ("invalid", "negative", "zero"))
    invalid_dates = 0
    for c in date_cols:
        if c in d.columns:
            invalid_dates += _count_invalid_dates(d[c], dayfirst)
    total = duplicates + missing + invalid_prices + invalid_dates
    return {"duplicates": duplicates, "missing": missing,
            "invalid_prices": invalid_prices, "invalid_dates": invalid_dates,
            "total_issues": total, "rows": int(len(d))}

# --------------------------------------------------------------------------
# Full pipeline
# --------------------------------------------------------------------------

def clean_dataset(
    df: pd.DataFrame, dataset: str, dayfirst: bool = True
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Run Steps 1–5 on a dataframe. Returns (cleaned_df, metrics).

    Requires dataset in DATASETS. Input df is not mutated. Never crashes on
    invalid values; problems are counted in metrics.
    """
    if dataset not in DATASETS:
        raise ValueError(f"Unknown dataset '{dataset}'. Choose from {list(DATASETS)}")
    cfg = DATASETS[dataset]

    missing_cols = [c for c in cfg["required_columns"] if c not in df.columns]
    if missing_cols:
        raise ValueError(f"Missing required columns for '{dataset}': {missing_cols}. "
                         f"Found: {list(df.columns)}")

    original_columns = list(df.columns)
    raw = df.copy(deep=True)
    rows_before = int(len(raw))
    q_before = quality_report(
        raw, id_col=cfg["id_col"], price_cols=cfg["price_cols"],
        date_cols=cfg["date_cols"], dayfirst=dayfirst)

    # ---- Step 1: safe handling — trim + missing
    work = trim_whitespace(raw)
    work, miss_metrics = handle_missing(
        work,
        id_cols=cfg["critical_ids"],
        fill_unknown=[c for c in cfg["fill_unknown"] if c not in cfg["critical_ids"]],
        numeric_median=cfg["numeric_median"],
    )

    # ---- Step 2: duplicates
    work, dup_metrics = remove_duplicates(work, id_col=cfg["id_col"])

    # ---- Step 3: area standardization
    for col in cfg["area_cols"]:
        work = standardize_areas(work, col)

    # ---- Step 4: mixed dates
    invalid_dates_total = 0
    for col in cfg["date_cols"]:
        work, date_metrics = standardize_dates(work, col, dayfirst=dayfirst)
        invalid_dates_total += date_metrics["invalid_dates_fixed"]

    # ---- Step 5: PKR price cleaning
    invalid_prices_total = 0
    for col in cfg["price_cols"]:
        work, price_metrics = clean_prices(work, col)
        invalid_prices_total += price_metrics["invalid_prices_fixed"]

    # ---- status normalization (casing + common variants)
    for col, kind in cfg["status_cols"].items():
        work = standardize_status(work, col, kind)

    rows_after = int(len(work))
    base_cols = [c for c in original_columns if c in work.columns]
    q_after = quality_report(
        work[base_cols], id_col=cfg["id_col"], price_cols=cfg["price_cols"],
        date_cols=cfg["date_cols"], dayfirst=dayfirst)

    metrics = {
        "dataset": dataset,
        "rows_before": rows_before,
        "rows_after": rows_after,
        "duplicates_removed": dup_metrics["duplicates_removed"],
        "exact_duplicates_removed": dup_metrics["exact_duplicates_removed"],
        "duplicate_ids_removed": dup_metrics["duplicate_ids_removed"],
        "missing_fixed_or_dropped": miss_metrics["missing_fixed_or_dropped"],
        "rows_dropped_missing": miss_metrics["rows_dropped_missing"],
        "missing_cells_filled": miss_metrics["missing_cells_filled"],
        "invalid_prices_fixed": invalid_prices_total,
        "invalid_dates_fixed": invalid_dates_total,
        # before/after quality (Chart 1 + summary)
        "issues_before": q_before["total_issues"],
        "issues_after": q_after["total_issues"],
        "duplicates_before": q_before["duplicates"],
        "duplicates_after": q_after["duplicates"],
        "missing_before": q_before["missing"],
        "missing_after": q_after["missing"],
        "invalid_prices_before": q_before["invalid_prices"],
        "invalid_prices_after": q_after["invalid_prices"],
        "invalid_dates_before": q_before["invalid_dates"],
        "invalid_dates_after": q_after["invalid_dates"],
    }
    return work.reset_index(drop=True), metrics

def clean_dataset_file(
    path: str | Path, dataset: str, dayfirst: bool = True
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Safe-load + clean_dataset. Raises friendly errors; never half-cleans."""
    cfg = DATASETS.get(dataset, {})
    df = load_csv_safe(path, required_columns=cfg.get("required_columns"))
    if df.empty:
        # Edge case: header-only / 0-row CSV -> safe empty result, no crash
        empty = df.copy()
        metrics = {
            "dataset": dataset, "rows_before": 0, "rows_after": 0,
            "duplicates_removed": 0, "exact_duplicates_removed": 0, "duplicate_ids_removed": 0,
            "missing_fixed_or_dropped": 0, "rows_dropped_missing": 0, "missing_cells_filled": 0,
            "invalid_prices_fixed": 0, "invalid_dates_fixed": 0,
            "issues_before": 0, "issues_after": 0, "duplicates_before": 0, "duplicates_after": 0,
            "missing_before": 0, "missing_after": 0, "invalid_prices_before": 0,
            "invalid_prices_after": 0, "invalid_dates_before": 0, "invalid_dates_after": 0,
        }
        return empty, metrics
    return clean_dataset(df, dataset, dayfirst=dayfirst)

def clean_all(
    raw_dir: str | Path | None = None,
    cleaned_dir: str | Path | None = None,
    dayfirst: bool = True,
) -> tuple[dict[str, pd.DataFrame], pd.DataFrame]:
    """Clean all 3 Sahulat datasets, export CSVs + summary_report.csv.

    Returns (cleaned_dataframes, summary_df). Per-dataset errors are caught
    and recorded in the summary instead of crashing the whole run.
    """
    raw_dir = Path(raw_dir) if raw_dir else RAW_DIR
    cleaned_dir = Path(cleaned_dir) if cleaned_dir else CLEANED_DIR
    cleaned_dir.mkdir(parents=True, exist_ok=True)

    results: dict[str, pd.DataFrame] = {}
    summary_rows: list[dict[str, Any]] = []
    for name, cfg in DATASETS.items():
        src = raw_dir / cfg["file"]
        try:
            df, metrics = clean_dataset_file(src, name, dayfirst=dayfirst)
            out = cleaned_dir / f"{name}_cleaned.csv"
            df.to_csv(out, index=False)
            metrics["output_file"] = out.name
            metrics["error"] = ""
            results[name] = df
        except (FileNotFoundError, pd.errors.EmptyDataError, ValueError) as exc:
            metrics = {"dataset": name, "rows_before": 0, "rows_after": 0,
                       "duplicates_removed": 0, "missing_fixed_or_dropped": 0,
                       "invalid_prices_fixed": 0, "invalid_dates_fixed": 0,
                       "issues_before": 0, "issues_after": 0, "output_file": "",
                       "error": str(exc)}
            results[name] = pd.DataFrame()
        summary_rows.append(metrics)

    summary = pd.DataFrame(summary_rows)
    summary_path = cleaned_dir / SUMMARY_FILENAME
    summary.to_csv(summary_path, index=False)
    return results, summary
