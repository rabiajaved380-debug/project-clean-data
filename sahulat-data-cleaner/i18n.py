"""i18n.py — English / Roman Urdu strings for the Sahulat data cleaner.

Roman Urdu = Urdu written with the Latin alphabet (e.g. "CSV file saaf karein").
Nothing here changes cleaning logic; only user-facing labels/messages.

Design note (for the viva):
  - `t(lang, key, **fmt)` looks a string up in EN/UR and `.format(**fmt)`s it,
    falling back to English, then to the raw key, so a missing string never crashes.
  - Metric keys in `cleaner.py` are snake_case (`rows_before`, `duplicates_removed`,
    ...). The UI never shows those raw keys: `kpi_*` gives human-readable KPI
    labels and `summary_cols` renames columns in summary tables — in BOTH languages.
  - `summary_cols` is also used by the CLI (app.py); `chart*` strings are used by
    charts.py. Keep every existing key name stable.
"""
from __future__ import annotations

EN = {
    # language picker
    "lang_title": "Choose language / Zubaan chunein",
    "lang_opt_en": "1. English",
    "lang_opt_ur": "2. Roman Urdu",
    "lang_prompt": "Enter 1 or 2",
    "lang_invalid": "Invalid choice. Please enter 1 (English) or 2 (Roman Urdu).",
    # sidebar sections + options
    "sec_language": "Language",
    "sec_dataset": "Dataset",
    "sec_source": "Source",
    "src_bundled": "Bundled sample",
    "src_upload": "Upload CSV",
    "upload_csv": "Messy CSV",
    # hero header status pills
    "pill_dataset": "Dataset",
    "pill_language": "Language",
    "pill_rows_cleaned": "rows cleaned",
    "pill_lang_en": "English",
    "pill_lang_ur": "Roman Urdu",
    # menu (CLI)
    "app_title": "Sahulat Data Cleaner",
    "app_subtitle": "Messy PKR bookings/customers/payments -> clean, reliable data",
    "menu_header": "Main Menu",
    "menu_1": "1. Clean CSV file",
    "menu_2": "2. View before/after stats",
    "menu_3": "3. Generate charts",
    "menu_4": "4. Exit",
    "menu_prompt": "Choose an option (1-4)",
    "menu_invalid": "Invalid choice. Please enter 1, 2, 3 or 4.",
    "goodbye": "Goodbye!",
    # clean CSV
    "clean_which": "Clean which dataset? (bookings / customers / payments) or 'custom' for your own file",
    "clean_invalid_dataset": "Unknown dataset. Choose bookings, customers, payments or custom.",
    "custom_path": "Enter full path to your CSV file",
    "custom_type": "What kind of data is it? (bookings / customers / payments)",
    "file_not_found": "File not found: {path}",
    "file_empty": "CSV is empty (no data rows): {path}",
    "bad_csv": "Could not read CSV: {err}",
    "missing_columns": "Missing required columns: {cols}. Found columns: {found}",
    "clean_ok": "Cleaned '{name}'. Rows {before} -> {after}. Saved to {out}",
    "clean_failed": "Could not clean this file safely: {err}",
    "no_files": "No raw CSVs found in {dir}. Run make_sample_data.py or add your files.",
    # stats
    "stats_header": "Before / After summary",
    "stats_none": "No stats yet — running full cleaning on all datasets first.",
    "stats_saved": "Summary report saved to {path}",
    "stats_hint": "(full report: {path})",
    # charts
    "charts_header": "Generating 3 charts",
    "charts_ok": "Charts saved to {dir}",
    "charts_insight": "Insight",
    "charts_failed": "Could not generate charts: {err}",
    # generic
    "error_prefix": "Error",
    "press_enter": "Press Enter to continue...",
    # human-readable KPI labels (replacing raw snake_case metric names)
    "kpi_rows_before": "Rows Before",
    "kpi_rows_after": "Rows After",
    "kpi_duplicates_removed": "Duplicates Removed",
    "kpi_missing_fixed": "Missing Fixed or Dropped",
    "kpi_invalid_prices": "Invalid Prices Fixed",
    "kpi_invalid_dates": "Invalid Dates Fixed",
    "kpi_issues_fixed": "Data Issues Fixed",
    # KPI delta badges
    "kpi_delta_duplicates": "-{n} duplicates",
    "kpi_delta_issues": "{pct}% data issues fixed",
    "kpi_delta_none": "no change",
    # human-readable summary-table column names
    "summary_cols": {
        "dataset": "Dataset", "rows_before": "Rows Before", "rows_after": "Rows After",
        "duplicates_removed": "Duplicates Removed",
        "missing_fixed_or_dropped": "Missing Fixed or Dropped",
        "invalid_prices_fixed": "Invalid Prices Fixed",
        "invalid_dates_fixed": "Invalid Dates Fixed",
        "issues_before": "Issues Before", "issues_after": "Issues After",
    },
    # tabs
    "tab_before_after": "Before vs. After",
    "tab_charts": "Charts & Insights",
    "tab_export": "Export & Summary",
    # tab 1 — before vs after
    "preview_raw": "Raw (before cleaning)",
    "preview_cleaned": "Cleaned (after)",
    "preview_top25": "top 25 rows",
    "step_breakdown": "Cleaning step breakdown",
    "col_step": "Step",
    "col_count": "Count",
    "issues_row": "Data issues total",
    "issues_before_arrow": "Issues before -> after",
    # tab 2 — charts
    "charts_subtitle": "Same Sahulat palette; value-labelled, presentation-ready.",
    # tab 3 — export & summary
    "export_header": "Download results",
    "download_cleaned": "Download cleaned CSV",
    "download_summary": "Download summary report",
    "summary_table": "Summary table",
    # waiting state
    "waiting_upload": "Upload a CSV to begin.",
    # chart strings
    "chart1_title": "Before vs. After Data Quality",
    "chart1_ylabel": "Total messy issues",
    "chart1_before": "Before cleaning",
    "chart1_after": "After cleaning",
    "chart1_insight": "Cleaning removed {pct}% of invalid/duplicate records, making booking totals reliable.",
    "chart2_title": "Bookings by Area (standardized)",
    "chart2_xlabel": "Number of bookings",
    "chart2_insight": "Standardizing area names revealed {area} as the highest-demand neighborhood.",
    "chart3_title": "Booking Price Distribution (cleaned PKR)",
    "chart3_xlabel": "Quoted price (PKR)",
    "chart3_ylabel": "Number of bookings",
    "chart3_insight": "Most Sahulat bookings fall between PKR {lo} and PKR {hi}.",
    "chart3_empty": "No valid cleaned prices to plot.",
    "no_data": "No cleaned data available.",
}

UR = {
    # language picker (Roman Urdu)
    "lang_title": "Zubaan chunein / Choose language",
    "lang_opt_en": "1. English",
    "lang_opt_ur": "2. Roman Urdu",
    "lang_prompt": "1 ya 2 darj karein",
    "lang_invalid": "Ghalat option. 1 (English) ya 2 (Roman Urdu) darj karein.",
    # sidebar sections + options
    "sec_language": "Zubaan",
    "sec_dataset": "Dataset",
    "sec_source": "Source",
    "src_bundled": "Shamil sample",
    "src_upload": "Apni CSV upload karein",
    "upload_csv": "Gandi CSV",
    # hero header status pills
    "pill_dataset": "Dataset",
    "pill_language": "Zubaan",
    "pill_rows_cleaned": "rows saaf",
    "pill_lang_en": "English",
    "pill_lang_ur": "Roman Urdu",
    # menu (CLI)
    "app_title": "Sahulat Data Cleaner",
    "app_subtitle": "Gandi PKR bookings/customers/payments -> saaf, bharosemand data",
    "menu_header": "Mukhya Menu",
    "menu_1": "1. CSV file saaf karein (Clean CSV file)",
    "menu_2": "2. Pehle/baad ki statistics dekhein (Before/after stats)",
    "menu_3": "3. Charts banayein (Generate charts)",
    "menu_4": "4. Bahar niklein (Exit)",
    "menu_prompt": "Apna option chunein (1-4)",
    "menu_invalid": "Ghalat option. 1, 2, 3 ya 4 darj karein.",
    "goodbye": "Khuda Hafiz!",
    # clean CSV
    "clean_which": "Kaunsa dataset saaf karein? (bookings / customers / payments) ya apni file ke liye 'custom'",
    "clean_invalid_dataset": "Unknown dataset. bookings, customers, payments ya custom chunein.",
    "custom_path": "Apni CSV file ka poora path darj karein",
    "custom_type": "Yeh data kis qisam ka hai? (bookings / customers / payments)",
    "file_not_found": "File nahi mili: {path}",
    "file_empty": "CSV khaali hai (koi data row nahi): {path}",
    "bad_csv": "CSV parh nahi saka: {err}",
    "missing_columns": "Zaroori columns ghayab hain: {cols}. Mojood columns: {found}",
    "clean_ok": "'{name}' saaf ho gaya. Rows {before} -> {after}. Yahan save hua: {out}",
    "clean_failed": "Is file ko mehfooz tareeqe se saaf nahi kiya ja saka: {err}",
    "no_files": "{dir} mein koi raw CSV nahi mili. make_sample_data.py chalayein ya apni files daalein.",
    # stats
    "stats_header": "Pehle / Baad ka khulasa",
    "stats_none": "Abhi koi stats nahi — pehle saare datasets saaf kar rahe hain.",
    "stats_saved": "Summary report yahan save hua: {path}",
    "stats_hint": "(poora report: {path})",
    # charts
    "charts_header": "3 charts banaye ja rahe hain",
    "charts_ok": "Charts yahan save hue: {dir}",
    "charts_insight": "Nateeja",
    "charts_failed": "Charts nahi ban sake: {err}",
    # generic
    "error_prefix": "Khata",
    "press_enter": "Jari rakhne ke liye Enter dabayein...",
    # human-readable KPI labels (replacing raw snake_case metric names)
    "kpi_rows_before": "Pehle Rows",
    "kpi_rows_after": "Baad Rows",
    "kpi_duplicates_removed": "Duplicates Hataye",
    "kpi_missing_fixed": "Missing Theek ya Hataye",
    "kpi_invalid_prices": "Invalid Prices Theek",
    "kpi_invalid_dates": "Invalid Dates Theek",
    "kpi_issues_fixed": "Data Issues Theek",
    # KPI delta badges
    "kpi_delta_duplicates": "-{n} duplicates",
    "kpi_delta_issues": "{pct}% data issues theek",
    "kpi_delta_none": "koi tabdeeli nahi",
    # human-readable summary-table column names
    "summary_cols": {
        "dataset": "Dataset", "rows_before": "Pehle Rows", "rows_after": "Baad Rows",
        "duplicates_removed": "Duplicates Hataye",
        "missing_fixed_or_dropped": "Missing Theek/Hataye",
        "invalid_prices_fixed": "Invalid Prices Theek",
        "invalid_dates_fixed": "Invalid Dates Theek",
        "issues_before": "Pehle Issues", "issues_after": "Baad Issues",
    },
    # tabs
    "tab_before_after": "Pehle vs Baad",
    "tab_charts": "Charts & Nateejay",
    "tab_export": "Export & Khulasa",
    # tab 1 — before vs after
    "preview_raw": "Raw (saaf karne se pehle)",
    "preview_cleaned": "Cleaned (baad)",
    "preview_top25": "top 25 rows",
    "step_breakdown": "Cleaning steps ka breakdown",
    "col_step": "Step",
    "col_count": "Tadaad",
    "issues_row": "Data issues kul",
    "issues_before_arrow": "Issues pehle -> baad",
    # tab 2 — charts
    "charts_subtitle": "Wahi Sahulat palette; value labels ke saath, presentation-ready.",
    # tab 3 — export & summary
    "export_header": "Results download karein",
    "download_cleaned": "Saaf CSV download karein",
    "download_summary": "Summary report download karein",
    "summary_table": "Summary table",
    # waiting state
    "waiting_upload": "Shuru karne ke liye CSV upload karein.",
    # chart strings (Roman Urdu labels)
    "chart1_title": "Pehle vs Baad Data Quality",
    "chart1_ylabel": "Kul messy issues",
    "chart1_before": "Saaf karne se pehle",
    "chart1_after": "Saaf karne ke baad",
    "chart1_insight": "Cleaning ne {pct}% invalid/duplicate records hataye, booking totals bharosemand hain.",
    "chart2_title": "Area ke hisaab se Bookings (standardized)",
    "chart2_xlabel": "Bookings ki tadaad",
    "chart2_insight": "Area names standardize karne se {area} sab se zyada demand wala area nazar aaya.",
    "chart3_title": "Booking Price Distribution (saaf PKR)",
    "chart3_xlabel": "Quoted price (PKR)",
    "chart3_ylabel": "Bookings ki tadaad",
    "chart3_insight": "Aksar Sahulat bookings PKR {lo} aur PKR {hi} ke darmiyan hain.",
    "chart3_empty": "Plot karne ke liye koi valid saaf price nahi.",
    "no_data": "Koi saaf data available nahi.",
}

STRINGS: dict[str, dict] = {"en": EN, "ur": UR}

def t(lang: str, key: str, **fmt) -> str:
    """Look up a string in the chosen language; fall back to English."""
    table = STRINGS.get(lang, EN)
    template = table.get(key, EN.get(key, key))
    if fmt:
        try:
            return template.format(**fmt)
        except (KeyError, IndexError):
            return template
    return template

def humanize_metric(lang: str, key: str) -> str:
    """Turn a raw snake_case metric key into a human-readable label.

    e.g. 'rows_before' -> 'Rows Before' (EN) / 'Pehle Rows' (Roman Urdu).
    Unknown keys fall back to a title-cased version of the key itself.
    """
    mapping = t(lang, "summary_cols")
    if isinstance(mapping, dict) and key in mapping:
        return mapping[key]
    return key.replace("_", " ").strip().title()

def choose_language() -> str:
    """Interactive language picker -> 'en' or 'ur'. Robust to bad input/EOF."""
    print(t("en", "lang_title"))
    print(t("en", "lang_opt_en"))
    print(t("en", "lang_opt_ur"))
    while True:
        try:
            choice = input(t("en", "lang_prompt") + ": ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            print()
            return "en"
        if choice in ("1", "en", "english", ""):
            return "en"
        if choice in ("2", "ur", "urdu", "roman urdu", "roman-urdu", "romanurdu"):
            return "ur"
        print(t("en", "lang_invalid"))
