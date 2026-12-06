"""charts.py — generate 3 saved PNG charts + one-line insights (EN / Roman Urdu).

Chart 1: Before vs. After data quality (grouped bar)
Chart 2: Bookings by standardized area (horizontal bar, top N)
Chart 3: Booking price distribution in cleaned PKR (histogram)

Sahulat matching chart theme (same palette as .streamlit/config.toml + app CSS):
  - Deep Navy  #0F2942  = "Before" bars, ink, titles
  - Teal       #0F766E / Mint #10B981 = "After" bars + primary bars
  - No top / right spines; light DASHED horizontal gridlines #E2E8F0
  - Crisp DPI 160, generous padding, DIRECT data value labels on every bar
  - Clean sans-serif font; headless 'Agg' backend (works offline)

Uses the matplotlib 'Agg' backend so it works headless / offline.
Reads cleaned CSVs from data/cleaned (or accepts in-memory dataframes).
Public API is unchanged: generate_charts(...) -> list[{'file','insight',...}].
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from cleaner import CHARTS_DIR, CLEANED_DIR, SUMMARY_FILENAME
from i18n import t

CHART1_FILE = "chart1_before_after_quality.png"
CHART2_FILE = "chart2_bookings_by_area.png"
CHART3_FILE = "chart3_price_distribution.png"

_PKR = "PKR"

# --------------------------------------------------------------------------
# Sahulat brand palette (identical hex codes to the app + config.toml)
# --------------------------------------------------------------------------
NAVY = "#0F2942"     # dark ink; "Before" bars
TEAL = "#0F766E"     # emerald-teal primary accent; "After" / primary bars
MINT = "#10B981"     # mint highlight
GRID = "#E2E8F0"     # subtle gridlines / borders
BG = "#FFFFFF"       # chart surface
INK = "#0F2942"      # text

DPI = 160            # crisp, slide-ready output
FIGSIZE = (8.5, 5.2) # generous size + padding


def _apply_theme() -> None:
    """Global matplotlib rcParams: clean sans font, light surface."""
    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["Inter", "Segoe UI", "DejaVu Sans", "Arial", "sans-serif"],
        "font.size": 10,
        "axes.titlesize": 13,
        "axes.titleweight": "600",
        "axes.titlecolor": NAVY,
        "axes.labelcolor": INK,
        "axes.edgecolor": GRID,
        "text.color": INK,
        "xtick.color": INK,
        "ytick.color": INK,
        "figure.facecolor": BG,
        "axes.facecolor": BG,
    })


def _style_ax(ax) -> None:
    """Sahulat axes style: drop top/right spines, dashed horizontal gridlines."""
    ax.spines["top"].set_visible(False)       # remove top spine
    ax.spines["right"].set_visible(False)     # remove right spine
    ax.spines["left"].set_color(GRID)
    ax.spines["bottom"].set_color(GRID)
    ax.grid(axis="y", linestyle="--", color=GRID, linewidth=0.8)  # light dashed
    ax.set_axisbelow(True)                    # grid behind the bars
    ax.tick_params(length=0, pad=4)


def _label_bars(ax, container, fmt: str = "%.0f", **kwargs) -> None:
    """Direct data value labels on bars (presentation-ready)."""
    ax.bar_label(container, fmt=fmt, color=INK, fontsize=9,
                 fontweight="600", padding=kwargs.pop("padding", 3), **kwargs)


# --------------------------------------------------------------------------
# Chart 1 — before vs after data quality
# --------------------------------------------------------------------------

def _load_summary(cleaned_dir: Path, summary: pd.DataFrame | None) -> pd.DataFrame:
    if summary is not None:
        return summary
    path = cleaned_dir / SUMMARY_FILENAME
    if path.exists():
        return pd.read_csv(path)
    return pd.DataFrame()

def chart1_before_after(
    summary: pd.DataFrame, charts_dir: Path, lang: str
) -> dict:
    """Grouped bar: total messy issues before vs after, per dataset + total."""
    before = pd.to_numeric(summary.get("issues_before", pd.Series(dtype=float)), errors="coerce").fillna(0)
    after = pd.to_numeric(summary.get("issues_after", pd.Series(dtype=float)), errors="coerce").fillna(0)
    names = summary.get("dataset", pd.Series(["?"] * len(summary))).astype(str).tolist()

    total_before = float(before.sum())
    total_after = float(after.sum())
    pct = round((total_before - total_after) / total_before * 100, 1) if total_before > 0 else 0.0

    labels = names + (["Total" if lang == "en" else "Kul"] if names else ["Total"])
    bvals = before.tolist() + [total_before]
    avals = after.tolist() + [total_after]

    _apply_theme()
    fig, ax = plt.subplots(figsize=FIGSIZE)
    x = range(len(labels))
    width = 0.38
    b1 = ax.bar([i - width / 2 for i in x], bvals, width,
                label=t(lang, "chart1_before"), color=NAVY)   # navy = before
    b2 = ax.bar([i + width / 2 for i in x], avals, width,
                label=t(lang, "chart1_after"), color=TEAL)    # teal = after
    _label_bars(ax, b1)
    _label_bars(ax, b2)
    ax.set_xticks(list(x))
    ax.set_xticklabels(labels)
    ax.set_ylabel(t(lang, "chart1_ylabel"))
    ax.set_title(t(lang, "chart1_title"), pad=12)
    ax.margins(y=0.15)                                        # room for value labels
    ax.legend(frameon=False, loc="upper right")
    _style_ax(ax)
    fig.tight_layout(pad=1.6)
    out = charts_dir / CHART1_FILE
    fig.savefig(out, dpi=DPI, facecolor=BG)
    plt.close(fig)
    return {"file": out.name, "insight": t(lang, "chart1_insight", pct=pct),
            "insight_key": "chart1_insight", "values": {"pct": pct,
            "total_before": total_before, "total_after": total_after}}

# --------------------------------------------------------------------------
# Chart 2 — bookings by (standardized) area
# --------------------------------------------------------------------------

def chart2_bookings_by_area(
    bookings: pd.DataFrame, charts_dir: Path, lang: str, top_n: int = 10
) -> dict:
    """Horizontal bar: top standardized areas by number of bookings."""
    if bookings is None or bookings.empty or "area" not in bookings.columns:
        counts = pd.Series(dtype=int)
    else:
        counts = bookings["area"].astype(str).str.strip().replace("", "Unknown").value_counts()
    counts = counts.sort_values(ascending=True).tail(top_n)

    _apply_theme()
    fig, ax = plt.subplots(figsize=FIGSIZE)
    if not counts.empty:
        bars = ax.barh(counts.index.tolist(), counts.values.tolist(), color=TEAL)  # teal primary
        _label_bars(ax, bars, padding=4)
        ax.margins(x=0.14)                                    # room for value labels
    ax.set_xlabel(t(lang, "chart2_xlabel"))
    ax.set_title(t(lang, "chart2_title"), pad=12)
    _style_ax(ax)
    fig.tight_layout(pad=1.6)
    out = charts_dir / CHART2_FILE
    fig.savefig(out, dpi=DPI, facecolor=BG)
    plt.close(fig)

    top_area = str(counts.index[-1]) if len(counts) else ("?" if lang == "en" else "?")
    insight = t(lang, "chart2_insight", area=top_area) if len(counts) else t(lang, "no_data")
    return {"file": out.name, "insight": insight, "insight_key": "chart2_insight",
            "values": {"area": top_area, "count": int(counts.iloc[-1]) if len(counts) else 0}}

# --------------------------------------------------------------------------
# Chart 3 — price distribution (cleaned PKR)
# --------------------------------------------------------------------------

def chart3_price_distribution(
    bookings: pd.DataFrame, charts_dir: Path, lang: str, price_col: str = "quoted_price"
) -> dict:
    """Histogram of cleaned PKR prices. NaN-safe; empty -> blank chart + note."""
    if bookings is not None and price_col in bookings.columns:
        prices = pd.to_numeric(bookings[price_col], errors="coerce").dropna()
    else:
        prices = pd.Series(dtype=float)
    prices = prices[prices > 0]

    _apply_theme()
    fig, ax = plt.subplots(figsize=FIGSIZE)
    if not prices.empty:
        bins = min(10, max(1, prices.nunique()))
        ax.hist(prices.tolist(), bins=bins, color=MINT, edgecolor="white")  # mint primary
        _label_bars(ax, ax.containers[0], padding=2)                        # bin counts
        ax.margins(y=0.14)
    else:
        ax.text(0.5, 0.5, t(lang, "chart3_empty"), ha="center", va="center",
                transform=ax.transAxes)
    ax.set_xlabel(t(lang, "chart3_xlabel"))
    ax.set_ylabel(t(lang, "chart3_ylabel"))
    ax.set_title(t(lang, "chart3_title"), pad=12)
    _style_ax(ax)
    fig.tight_layout(pad=1.6)
    out = charts_dir / CHART3_FILE
    fig.savefig(out, dpi=DPI, facecolor=BG)
    plt.close(fig)

    if prices.empty:
        insight = t(lang, "chart3_empty")
        lo = hi = 0
    else:
        lo = int(prices.quantile(0.25))
        hi = int(prices.quantile(0.75))
        insight = t(lang, "chart3_insight", lo=f"{lo:,}", hi=f"{hi:,}")
    return {"file": out.name, "insight": insight, "insight_key": "chart3_insight",
            "values": {"lo": lo, "hi": hi, "n": int(len(prices))}}

# --------------------------------------------------------------------------
# Orchestration
# --------------------------------------------------------------------------

def generate_charts(
    cleaned_dir: str | Path | None = None,
    charts_dir: str | Path | None = None,
    lang: str = "en",
    summary: pd.DataFrame | None = None,
    bookings: pd.DataFrame | None = None,
    chart_prefix_titles: bool = True,
) -> list[dict]:
    """Generate all 3 charts. Returns list of {'file','insight',...} dicts.

    Empty/missing data is handled gracefully (blank chart + 'no data' note),
    never a crash. Reads cleaned CSVs from disk if dataframes aren't passed.
    """
    cleaned_dir = Path(cleaned_dir) if cleaned_dir else CLEANED_DIR
    charts_dir = Path(charts_dir) if charts_dir else CHARTS_DIR
    charts_dir.mkdir(parents=True, exist_ok=True)

    summary = _load_summary(cleaned_dir, summary)
    if bookings is None:
        bpath = cleaned_dir / "bookings_cleaned.csv"
        bookings = pd.read_csv(bpath) if bpath.exists() else pd.DataFrame()

    results = [
        chart1_before_after(summary, charts_dir, lang),
        chart2_bookings_by_area(bookings, charts_dir, lang),
        chart3_price_distribution(bookings, charts_dir, lang),
    ]
    return results
