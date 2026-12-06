# Sahulat Data Cleaner

**Sahulat** — a (hypothetical) Karachi home-services platform matching customers with
AC-repair / plumbing / electrical / cleaning providers, paid in **PKR**. This tool turns
messy exports — `bookings_messy.csv`, `customers_messy.csv`, `payments_messy.csv` — into
clean, reliable data, with **reusable functions**, **error handling**, **before/after
metrics**, **3 charts**, **3 documented tests**, a **CLI** (English **or Roman Urdu**),
and a **Streamlit** stretch UI.

> **Data note:** no real Sahulat export is bundled. `data/raw/*_messy.csv` currently
> contain **clearly-labeled synthetic** messy samples (see `make_sample_data.py`).
> Drop your real CSVs in with the **same schema** — no code changes needed.

---

## 1. Problem framing (Sahulat)

Messy data breaks Sahulat in concrete ways; this pipeline fixes each:

- **Duplicate bookings/payments** prevent accurate provider payouts and inflate revenue.
- **Inconsistent city/area names** (`dha`, `D.H.A`, `DHA Karachi`, `gulshan`,
  `Gulshan e Iqbal`, `Gulshan-e-Iqbal`, casing/spacing/typos) break provider↔customer
  matching and per-area demand analysis.
- **Text/invalid PKR prices** (`Rs. 1,500`, `PKR 2000`, `1.5k`, `five hundred`, `abc`,
  `-200`, `0`, empty) break revenue calculation and payout totals.
- **Mixed date formats** (`YYYY-MM-DD`, `DD/MM/YYYY`, `DD-MM-YYYY`, `DD-Mon-YYYY`,
  `YYYY/MM/DD`, `YYYYMMDD`, unparseable) break chronological reporting and trend charts.
- **Missing critical IDs / missing fields** (`booking_id`, `customer_id`, `payment_id`,
  `booking_id` on payments) break joins; non-critical gaps pollute aggregates.

### My 5-line plan

1. **Lock scope** — one rock-solid pipeline on the 3 messy CSVs via reusable `cleaner.py` functions; no stretch work until core + tests + charts pass.
2. **Profile first** — inspect raw CSVs (`shape`, `info()`, `isna().sum()`, `duplicated().sum()`, unique samples) into a raw-stats table; freeze schema before cleaning.
3. **Clean in 5 named steps** — trim + safe-load + drop-missing-critical/fill-`Unknown`/median → drop exact duplicates + duplicate IDs (counted) → area dictionary → mixed-date coerce to `YYYY-MM-DD` (log invalid) → PKR clean (strip `PKR`/`Rs.`/`,`/`k`/word amounts, `errors="coerce"`, flag/remove negative/zero/NaN) → export `data/cleaned/*_cleaned.csv` + `summary_report.csv`.
4. **3 PNG charts + insights** — before/after data-quality bar; horizontal bar of bookings by standardized area; cleaned-PKR price distribution.
5. **CLI (EN/Roman Urdu) + validation** — menu 1-4, friendly errors (`FileNotFoundError`, `EmptyDataError`, missing columns, bad input), 3 documented tests, this README, Mermaid flowchart, AI declaration; Streamlit stretch after core.

---

## 2. Folder structure

```
sahulat-data-cleaner/
├── data/
│   ├── raw/          # bookings_messy.csv, customers_messy.csv, payments_messy.csv  (+ SYNTHETIC samples)
│   └── cleaned/      # *_cleaned.csv + summary_report.csv
├── charts/           # 3 saved PNG charts
├── cleaner.py        # core cleaning functions (easy to explain & test)
├── charts.py         # 3 chart generators + insights
├── i18n.py           # English / Roman Urdu strings
├── app.py            # CLI menu (English/Roman Urdu)
├── app_streamlit.py  # Streamlit UI (STRETCH)
├── test_cleaner.py   # 3 documented tests (normal, invalid, edge)
├── make_sample_data.py  # regenerate synthetic messy samples
└── README.md
```

---

## 3. Schemas (required columns)

| dataset | required columns | critical IDs (row dropped if missing) | non-critical fills | price col | date col(s) | area col |
|---|---|---|---|---|---|---|
| bookings | `booking_id, customer_id, service_type, area, booking_date, quoted_price` | `booking_id`, `customer_id` | `provider_id`, `service_type`, `area`, `booking_status`→`Unknown` | `quoted_price` | `booking_date` | `area` |
| customers | `customer_id, name, area` | `customer_id` | `name`, `area`, `city`, `phone`→`Unknown` | — | `joined_date` | `area` |
| payments | `payment_id, booking_id, amount_pkr, payment_status, payment_date` | `payment_id`, `booking_id` | `customer_id`, `payment_method`, `payment_status`→`Unknown`; status variants→`Paid/Pending/Failed/Cancelled/Refunded` | `amount_pkr` | `payment_date` | — |

Extra columns are preserved. Nothing is silently mutated in place.

---

## 4. How to run

```bash
# from sahulat-data-cleaner/
python make_sample_data.py        # (re)generate synthetic messy samples into data/raw/
python app.py                     # CLI menu; first pick 1. English  2. Roman Urdu
python -m pytest test_cleaner.py -v      # run the tests   (or: python test_cleaner.py)
streamlit run app_streamlit.py    # stretch web UI (English/Roman Urdu toggle)
```

**CLI menu:** `1. Clean CSV file` (bundled `bookings|customers|payments` or `custom` path
+ dataset type) · `2. View before/after stats` · `3. Generate charts` · `4. Exit`.
Invalid options re-prompt; nothing crashes.

**Language:** at startup choose `1` = **English**, `2` = **Roman Urdu**. All prompts,
messages, menu labels, **and chart titles/labels/insights** switch. (Roman Urdu =
Urdu in Latin script.)

### Reusable API (`cleaner.py`)

```python
from cleaner import (load_csv_safe, inspect_csv, trim_whitespace, handle_missing,
    remove_duplicates, standardize_areas, standardize_dates, clean_prices, parse_price,
    clean_dataset, clean_dataset_file, clean_all, quality_report)
from charts import generate_charts

df, metrics = clean_dataset_file("data/raw/bookings_messy.csv", "bookings")
cleaned, summary = clean_all()                 # 3 datasets + summary_report.csv
for chart in generate_charts(lang="ur"):       # or lang="en"
    print(chart["file"], chart["insight"])
```

---

## 5. The 5 cleaning steps (one small function each)

1. **Handle missing & safe loading** — `load_csv_safe()` (friendly `FileNotFoundError`,
   `EmptyDataError`, missing-column `ValueError`, `ParserError`) + `trim_whitespace()`
   (`.str.strip()` on every string cell; empty/`nan`/`null`/`n/a`→`NaN`) +
   `handle_missing()` (**drop rows missing critical IDs**; fill non-critical with
   `"Unknown"`; numeric-median where appropriate; nothing crashes).
2. **Remove duplicates** — `remove_duplicates()`: `drop_duplicates()` **and**
   `subset=[id_col], keep="first"`; **counted** (`duplicates_removed`,
   `exact_duplicates_removed`, `duplicate_ids_removed`).
3. **Standardize area names** — `standardize_areas()` + `AREA_MAP`: `.strip()`,
   collapse spaces, `.title()`, punctuation/case-insensitive key, typo map
   (`dha`/`D.H.A`/`DHA Karachi`→**DHA**; `gulshan`/`Gulshan e Iqbal`→**Gulshan-e-Iqbal**;
   `clifton`→**Clifton**; `saddar`→**Saddar**; `gulberg`→**Gulberg**; `F-7`…);
   missing→`Unknown`.
4. **Standardize mixed dates** — `standardize_dates()`: robust element-wise parser;
   **ISO `YYYY-MM-DD` is never day-first flipped**; `dayfirst=True` for ambiguous
   `DD/MM/YYYY` (PK); `DD-Mon-YYYY`, `YYYY/MM/DD`, `YYYYMMDD`, 2-digit years, time
   portions; `errors="coerce"`, invalid→empty + **counted** (`invalid_dates_fixed`);
   output single format **`YYYY-MM-DD`**.
5. **Clean prices & text amounts** — `clean_prices()` + `parse_price()`:
   strip `PKR`/`Rs.`/`rs`/`rupee(s)`/`/-`/`₹`, commas, spaces; convert `1.5k`→1500,
   `2K`→2000, **word amounts** (`five hundred`→500, `two hundred fifty`→250,
   `words_to_number()`); `pd.to_numeric(errors="coerce")`; **negative/zero invalid**
   (flagged + NaN); missing→NaN; `<col>_valid` flag; safe revenue sums (NaN excluded);
   `invalid_prices_fixed` counted. NaN-safe, never crashes.

### Before/after metrics (`summary_report.csv`, one row per dataset)

`rows_before`, `rows_after`, `duplicates_removed`, `missing_fixed_or_dropped`
(+ `rows_dropped_missing` + `missing_cells_filled`), `invalid_prices_fixed`,
`invalid_dates_fixed`, plus quality counts `issues_before/after`,
`duplicates_/missing_/invalid_prices_/invalid_dates_ before/after`, `output_file`, `error`.

`total_issues = duplicates + missing + invalid_prices + invalid_dates`. Invalid values
are **not** silently fixed into fake numbers; unparseable→NaN is counted as missing.
Cleaned CSVs exported to `data/cleaned/*_cleaned.csv`.

---

## 6. The 3 charts (`charts/`, matplotlib, saved PNG, headless)

| chart | type | one-line insight (from my synthetic run) |
|---|---|---|
| `chart1_before_after_quality.png` | grouped bar: total messy issues before vs after | "Cleaning removed **50.0%** of invalid/duplicate records, making booking totals reliable." |
| `chart2_bookings_by_area.png` | horizontal bar: top standardized areas | "Standardizing area names revealed **Gulshan-e-Iqbal** as the highest-demand neighborhood." |
| `chart3_price_distribution.png` | histogram: cleaned PKR price distribution | "Most Sahulat bookings fall between **PKR 1,200** and **PKR 2,250**." |

Insights are computed from your data at run time and printed/shown; **Roman Urdu**
labels when `lang="ur"`. Empty data → blank chart + note, no crash.

---

## 7. Error handling

- **Missing file** → `FileNotFoundError` → friendly message, no crash (CLI re-prompts).
- **Empty CSV** → `pd.errors.EmptyDataError` (0-byte) **or** header-only/0-row → safe
  empty result, `rows_after=0`, no division-by-zero.
- **Wrong columns** → required-column check before cleaning → clear `ValueError`.
- **Corrupted / non-numeric** values → `errors="coerce"`, **never** crash on `int()`/`float()`.
- **Invalid prices** (`abc`, `-200`, `0`, empty) → NaN + `<col>_valid=False` + counted.
- **Invalid dates** → NaT + counted; **invalid menu input** → loop/prompt cleanly;
  **EOF/Ctrl-C** → graceful exit; `clean_all()` records per-dataset `error` instead of aborting.

---

## 8. Flowchart

```mermaid
flowchart TD
    A([Start]) --> B[Load CSV]
    B --> C{File exists?}
    C -- No --> Z[Friendly error / re-prompt] --> B
    C -- Yes --> D{Empty CSV?}
    D -- Yes --> E[Safe empty result: 0 rows] --> OUT
    D -- No --> V{Required columns present?}
    V -- No --> Z2[Clear error: missing columns] --> END([Exit])
    V -- Yes --> S1[Step 1: Trim whitespace + handle missing\n drop critical-ID rows, fill Unknown/median]
    S1 --> S2[Step 2: Remove exact duplicates + duplicate IDs keep=first]
    S2 --> S3[Step 3: Standardize area names via dictionary]
    S3 --> S4[Step 4: Parse mixed dates, coerce, output YYYY-MM-DD]
    S4 --> S5[Step 5: Clean PKR prices, coerce, flag invalid, NaN-safe]
    S5 --> M[Compute before/after counts\n rows, duplicates, missing, invalid_prices, invalid_dates]
    M --> OUT[Export data/cleaned/*_cleaned.csv]
    OUT --> SUM[Write data/cleaned/summary_report.csv]
    SUM --> C1[Chart 1: Before vs After data quality]
    SUM --> C2[Chart 2: Bookings/revenue by area]
    SUM --> C3[Chart 3: Price distribution / trend over time]
    C1 --> CH[Save 3 PNGs to charts/]
    C2 --> CH
    C3 --> CH
    CH --> END
    subgraph Errors[Error handling throughout]
      E1[FileNotFoundError] ; E2[EmptyDataError] ; E3[Missing columns] ; E4[Invalid input -> re-prompt] ; E5[errors=coerce]
    end
```

---

## 9. Tests — 3 documented cases (`test_cleaner.py`)

Run `python -m pytest test_cleaner.py -v` (or `python test_cleaner.py`). 5 tests total
(3 required + 2 bonus unit tests). **Actual results below are from my run on Python
3.14.6 / pandas 3.0.3 / pytest 9.0.3 — all PASSED.**

| Test Type | Input Scenario | Expected Result | Actual Result |
|-----------|----------------|-----------------|---------------|
| **Normal** | Valid messy CSV with a duplicate row, `"Rs. 1,500"`, `dha` + `D.H.A`, mixed dates (`05/01/2024` + `2024-01-07`) | Cleaned DataFrame; duplicate removed; price `1500.0`; area `DHA`; `YYYY-MM-DD`; ISO not day-first-flipped | **PASS** — rows 3→2, `duplicates_removed=1`, `quoted_price=1500.0`, `area={DHA}`, `B001=2024-01-05`, `B002=2024-01-07` |
| **Invalid** | Non-existent file path; CSV missing required columns; bad price `"abc"` | Catches error gracefully, clear message, no crash; invalid price→NaN+flag; `parse_price("abc")=(None,'invalid')` | **PASS** — `FileNotFoundError` + `ValueError("Missing required columns")` raised cleanly; `"abc"`→NaN; valid row unaffected; `invalid_prices_fixed>=1`; never crashes |
| **Edge** | Empty CSV (header only, 0 rows); all-NaN price column | Handles 0 rows safely; reports 0 cleaned rows; no division-by-zero; no crash; safe revenue sum | **PASS** — `rows_before=rows_after=0`, metrics all 0; all-NaN prices safe; `sum()==0.0`; no crash |

Bonus unit tests: price repairs (`Rs.1,500`/`PKR`/`1.5k`/`five hundred`/negative/zero/
missing), `words_to_number`, area variants, mixed-date parsing incl. invalid + ISO.

---

## 10. Results on the bundled synthetic data

`python make_sample_data.py && python app.py` (or `clean_all()`). Source → cleaned:

| dataset | rows before | rows after | duplicates removed | missing fixed/dropped | invalid prices fixed | invalid dates fixed | issues before | issues after |
|---|---|---|---|---|---|---|---|---|
| bookings | 23 | 19 | 2 | 3 | 3 | 1 | 9 | 5 |
| customers | 20 | 17 | 2 | 3 | 0 | 1 | 5 | 1 |
| payments | 19 | 16 | 2 | 1 | 2 | 1 | 6 | 4 |
| **total** | **62** | **52** | **6** | **7** | **5** | **3** | **20** | **10** |

Overall **total messy issues reduced 20 → 10 (−50%)**. Cleaned outputs in
`data/cleaned/`, summary in `data/cleaned/summary_report.csv`, charts in `charts/`.

---

## 11. Stretch goals

- **Streamlit** `app_streamlit.py` — language toggle, upload/select messy CSV, dataset
  type, before/after metrics, cleaned preview, 3 charts, download cleaned CSV + summary.
- **Roman Urdu / English** everywhere (CLI + charts + Streamlit).
- Extra: payment-status normalization; `price_valid` flag; `clean_all()` per-dataset error capture.

---

## 12. Environment

Python 3.14 + **pandas 3.0.3** + **matplotlib** + **pytest** (+ **streamlit** for the
stretch UI). No network needed. NOTE: on pandas 3, `dayfirst=True` would flip ISO
`YYYY-MM-DD`, so this project uses its own robust parser (ISO year-first is never
day-first) rather than relying on `format="mixed"`.

---

## 13. AI declaration (mandatory)

**AI tools used.** This project was built with the help of an **AI coding assistant**
(an AI agent harness) used to scaffold the folder structure, write and review
`cleaner.py`, `charts.py`, `i18n.py`, `app.py`, `app_streamlit.py`, `test_cleaner.py`,
`make_sample_data.py`, and this README, and to generate **clearly-labeled synthetic**
sample data and bilingual **English/Roman Urdu** strings.

- No AI is used *inside* the data-cleaning logic; cleaning is deterministic pandas/Python.
- No external AI APIs, network calls, or model inference occur at runtime; everything runs offline.
- The bundled `data/raw/*_messy.csv` are **synthetic samples**, not real Sahulat records.
- All generated code and tests were run and verified locally (`pytest`, CLI, Streamlit);
  results in §9/§10 are actual outputs, not fabricated.
- Anyone using real customer/booking data is responsible for data privacy/compliance;
  no secrets/keys are read or stored by this tool.
