"""app.py — Sahulat Data Cleaner CLI (English / Roman Urdu).

Menu:
    1. Clean CSV file
    2. View before/after stats
    3. Generate charts
    4. Exit

Run:  python app.py
Robust: missing file / empty CSV / wrong columns / bad input never crash.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

from cleaner import (
    CHARTS_DIR,
    CLEANED_DIR,
    DATASETS,
    RAW_DIR,
    SUMMARY_FILENAME,
    clean_all,
    clean_dataset,
    clean_dataset_file,
    load_csv_safe,
)
from charts import generate_charts
from i18n import choose_language, t

STATE: dict = {"summary": None, "cleaned": {}}

SUMMARY_DISPLAY_COLS = [
    "dataset", "rows_before", "rows_after", "duplicates_removed",
    "missing_fixed_or_dropped", "invalid_prices_fixed", "invalid_dates_fixed",
    "issues_before", "issues_after",
]

# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------

def _print(msg: str = "") -> None:
    print(msg)

def _rename_summary_cols(df: pd.DataFrame, lang: str) -> pd.DataFrame:
    mapping = t(lang, "summary_cols")
    if isinstance(mapping, dict):
        cols = [mapping.get(c, c) for c in df.columns]
        out = df.copy()
        out.columns = cols
        return out
    return df

def _safe_input(prompt: str) -> str | None:
    try:
        return input(prompt).strip()
    except (EOFError, KeyboardInterrupt):
        _print()
        return None

def _ask_dataset(lang: str) -> str | None:
    """Ask which dataset; returns dataset name, 'custom', or None."""
    _print(t(lang, "clean_which") + ":")
    choice = _safe_input("> ")
    if choice is None:
        return None
    c = choice.strip().lower()
    if c in DATASETS:
        return c
    if c == "custom":
        return "custom"
    _print(t(lang, "clean_invalid_dataset"))
    return None

# --------------------------------------------------------------------------
# Menu actions
# --------------------------------------------------------------------------

def action_clean_csv(lang: str) -> None:
    """Menu 1 — clean one CSV file with full error handling."""
    choice = _ask_dataset(lang)
    if choice is None:
        return

    if choice == "custom":
        path_str = _safe_input(t(lang, "custom_path") + ": ")
        if not path_str:
            return
        type_str = (_safe_input(t(lang, "custom_type") + ": ") or "").strip().lower()
        if type_str not in DATASETS:
            _print(t(lang, "clean_invalid_dataset"))
            return
        dataset = type_str
        src = Path(path_str).expanduser()
    else:
        dataset = choice
        src = RAW_DIR / DATASETS[dataset]["file"]

    try:
        df, metrics = clean_dataset_file(src, dataset)
    except FileNotFoundError as exc:
        _print(t(lang, "file_not_found", path=str(exc).replace("File not found: ", "")))
        return
    except pd.errors.EmptyDataError as exc:
        _print(t(lang, "file_empty", path=str(exc)))
        return
    except ValueError as exc:
        msg = str(exc)
        if "Missing required columns" in msg:
            _print(t(lang, "missing_columns",
                     cols=msg.split("Found:")[0].split(":", 1)[-1].strip(),
                     found=msg.split("Found:")[-1].strip()))
        else:
            _print(t(lang, "clean_failed", err=msg))
        return
    except Exception as exc:  # noqa: BLE001 - interface must not crash
        _print(t(lang, "clean_failed", err=str(exc)))
        return

    CLEANED_DIR.mkdir(parents=True, exist_ok=True)
    out = CLEANED_DIR / f"{dataset}_cleaned.csv"
    df.to_csv(out, index=False)
    STATE["cleaned"][dataset] = df
    _print(t(lang, "clean_ok", name=dataset, before=metrics["rows_before"],
             after=metrics["rows_after"], out=out))
    _print_stats_table(pd.DataFrame([metrics]), lang)

def _print_stats_table(summary: pd.DataFrame, lang: str) -> None:
    if summary is None or summary.empty:
        _print(t(lang, "no_data"))
        return
    cols = [c for c in SUMMARY_DISPLAY_COLS if c in summary.columns]
    _print(_rename_summary_cols(summary[cols], lang).to_string(index=False))

def action_view_stats(lang: str) -> None:
    """Menu 2 — view before/after stats (summary_report.csv)."""
    _print(t(lang, "stats_header") + ":")
    summary_path = CLEANED_DIR / SUMMARY_FILENAME

    if STATE.get("summary") is not None:
        summary = STATE["summary"]
    elif summary_path.exists():
        summary = pd.read_csv(summary_path)
    else:
        _print(t(lang, "stats_none"))
        try:
            _, summary = clean_all()
            STATE["summary"] = summary
        except Exception as exc:  # noqa: BLE001
            _print(t(lang, "clean_failed", err=str(exc)))
            return

    _print_stats_table(summary, lang)
    _print(t(lang, "stats_hint", path=summary_path))

def action_generate_charts(lang: str) -> None:
    """Menu 3 — generate the 3 PNG charts + one-line insights."""
    _print(t(lang, "charts_header") + "...")
    summary_path = CLEANED_DIR / SUMMARY_FILENAME
    try:
        if not summary_path.exists():
            _, summary = clean_all()
            STATE["summary"] = summary
        results = generate_charts(lang=lang)
    except Exception as exc:  # noqa: BLE001 - interface must not crash
        _print(t(lang, "charts_failed", err=str(exc)))
        return

    for r in results:
        _print(f"- {r['file']}")
        _print(f"  {t(lang, 'charts_insight')}: {r['insight']}")
    _print(t(lang, "charts_ok", dir=str(CHARTS_DIR)))

# --------------------------------------------------------------------------
# Main loop
# --------------------------------------------------------------------------

def main() -> int:
    lang = choose_language()

    _print("=" * 52)
    _print("  " + t(lang, "app_title"))
    _print("  " + t(lang, "app_subtitle"))
    _print("=" * 52)

    while True:
        _print()
        _print(t(lang, "menu_header") + ":")
        _print("  " + t(lang, "menu_1"))
        _print("  " + t(lang, "menu_2"))
        _print("  " + t(lang, "menu_3"))
        _print("  " + t(lang, "menu_4"))
        choice = _safe_input(t(lang, "menu_prompt") + ": ")

        if choice is None:                 # EOF / Ctrl-C -> exit cleanly
            _print(t(lang, "goodbye"))
            return 0
        if choice == "4":
            _print(t(lang, "goodbye"))
            return 0
        if choice == "1":
            action_clean_csv(lang)
        elif choice == "2":
            action_view_stats(lang)
        elif choice == "3":
            action_generate_charts(lang)
        else:
            _print(t(lang, "menu_invalid"))   # invalid input -> loop cleanly

if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print()
        sys.exit(0)
