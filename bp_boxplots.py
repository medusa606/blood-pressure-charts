#!/usr/bin/env python3
"""Box-and-whisker plots of blood pressure readings, grouped by year.

Recreates the MATLAB `boxplot` charts: IQR boxes (blue), median line (red),
dashed whiskers out to the furthest reading within 1.5 x IQR, and outliers
beyond that as red '+' markers. A final "last 3" box shows the three most
recent measurement sessions.

Beside each box, a narrower green box shows the "best" reading of each
session (the lowest of the 1-3 readings by default, or the last one), with
the yearly medians of those best readings joined by a line.

Usage:
    python bp_boxplots.py [--csv data/blood_pressure.csv] [--out charts] [--last N]
                          [--min-sessions N] [--best lowest|last|none]
"""
import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

MEASURES = {
    "Systolic": ["sys1", "sys2", "sys3"],
    "Diastolic": ["dia1", "dia2", "dia3"],
}


def matlab_stats(values, label, whis=1.5):
    """Box statistics computed the way MATLAB's boxplot does it.

    MATLAB's prctile uses the midpoint ("hazen") percentile definition,
    which differs slightly from numpy's default linear interpolation.
    """
    v = np.sort(np.asarray(values, dtype=float))
    q1, med, q3 = np.percentile(v, [25, 50, 75], method="hazen")
    iqr = q3 - q1
    lo_lim, hi_lim = q1 - whis * iqr, q3 + whis * iqr
    inside = v[(v >= lo_lim) & (v <= hi_lim)]
    return {
        "label": label,
        "q1": q1,
        "med": med,
        "q3": q3,
        "whislo": inside.min(),
        "whishi": inside.max(),
        "fliers": v[(v < lo_lim) | (v > hi_lim)],
    }


def load(csv_path):
    df = pd.read_csv(csv_path, parse_dates=["date"])
    return df.sort_values("date").reset_index(drop=True)


def readings(df, cols):
    """All individual readings (1-3 per session) as a flat array."""
    return df[cols].to_numpy().ravel()[~np.isnan(df[cols].to_numpy().ravel())]


def year_groups(df, min_sessions):
    """Group sessions by year, folding sparse years into the year before.

    A year with fewer than `min_sessions` sessions (e.g. 2022, one session)
    would draw as a flat line, so it joins the previous group, which is then
    labelled with its range (e.g. "2021-22").
    """
    groups = []  # [first_year, last_year, frame]
    for year, g in df.groupby(df["date"].dt.year):
        if groups and len(g) < min_sessions:
            groups[-1][1] = year
            groups[-1][2] = pd.concat([groups[-1][2], g])
        else:
            groups.append([year, year, g])
    return [
        (str(a) if a == b else f"{a}-{str(b)[-2:]}", g) for a, b, g in groups
    ]


def best_readings(df, cols, method):
    """One value per session: the lowest reading, or the last one taken."""
    vals = df[cols]
    if method == "lowest":
        out = vals.min(axis=1)
    else:  # "last": the final non-empty reading of the session
        out = vals.ffill(axis=1).iloc[:, -1]
    return out.dropna().to_numpy()


ALL_STYLE = dict(
    boxprops=dict(color="blue", linewidth=0.8),
    medianprops=dict(color="red", linewidth=0.8),
    whiskerprops=dict(color="black", linestyle=(0, (6, 4)), linewidth=0.8),
    capprops=dict(color="black", linewidth=0.8),
    flierprops=dict(marker="+", markeredgecolor="red", markersize=9, linestyle="none"),
)
BEST_COLOUR = "#1b9e3a"
BEST_STYLE = dict(
    patch_artist=True,
    boxprops=dict(edgecolor=BEST_COLOUR, facecolor="#1b9e3a22", linewidth=1.0),
    medianprops=dict(color=BEST_COLOUR, linewidth=1.6),
    whiskerprops=dict(color=BEST_COLOUR, linestyle=(0, (6, 4)), linewidth=0.8),
    capprops=dict(color=BEST_COLOUR, linewidth=0.8),
    flierprops=dict(marker="x", markeredgecolor=BEST_COLOUR, markersize=7, linestyle="none"),
)


def plot_measure(df, name, cols, out_dir, last_n, min_sessions, best):
    groups = year_groups(df, min_sessions)
    if last_n:
        groups.append((f"last {last_n}", df.tail(last_n)))
    stats = [matlab_stats(readings(g, cols), label) for label, g in groups]
    x = np.arange(1, len(stats) + 1)

    fig, ax = plt.subplots(figsize=(10, 6.56), dpi=100)
    if best == "none":
        ax.bxp(stats, positions=x, widths=0.5, **ALL_STYLE)
    else:
        best_stats = [matlab_stats(best_readings(g, cols, best), label) for label, g in groups]
        ax.bxp(stats, positions=x - 0.17, widths=0.3, **ALL_STYLE)
        ax.bxp(best_stats, positions=x + 0.18, widths=0.22, **BEST_STYLE)
        n_years = len(stats) - (1 if last_n else 0)  # trend line skips the "last N" box
        ax.plot(x[:n_years] + 0.18, [s["med"] for s in best_stats[:n_years]],
                color=BEST_COLOUR, linewidth=1.2, marker="o", markersize=4, zorder=3)
        ax.set_xticks(x, [s["label"] for s in stats])
        label = "lowest of each session" if best == "lowest" else "last reading of each session"
        ax.legend(
            handles=[
                Patch(edgecolor="blue", facecolor="white", label="all readings"),
                Patch(edgecolor=BEST_COLOUR, facecolor="#1b9e3a22", label=f"best: {label}"),
                Line2D([], [], color=BEST_COLOUR, marker="o", markersize=4, label="best: yearly median"),
            ],
            loc="upper right", fontsize=10, framealpha=0.95,
        )
    ax.set_title(f"{name} mm Hg", fontweight="bold", fontsize=13)
    ax.yaxis.grid(True, color="#dddddd", linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(labelsize=12, direction="in")
    fig.tight_layout()

    out = Path(out_dir) / f"{name.lower()}.png"
    fig.savefig(out, facecolor="white")
    plt.close(fig)
    print(f"wrote {out}")
    for i, s in enumerate(stats):
        line = f"  {s['label']:>7}: all median {s['med']:.1f} (IQR {s['q1']:.1f}-{s['q3']:.1f})"
        if best != "none":
            b = best_stats[i]
            line += f" | best median {b['med']:.1f} (IQR {b['q1']:.1f}-{b['q3']:.1f})"
        print(line)


def main():
    here = Path(__file__).parent
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--csv", default=here / "data" / "blood_pressure.csv")
    ap.add_argument("--out", default=here / "charts")
    ap.add_argument("--last", type=int, default=3, help="sessions in the 'last N' box (0 to hide)")
    ap.add_argument("--min-sessions", type=int, default=2,
                    help="years with fewer sessions are merged into the previous year")
    ap.add_argument("--best", choices=["lowest", "last", "none"], default="lowest",
                    help="overlay a 'best reading' box per year: lowest of each session, "
                         "last reading of each session, or none")
    args = ap.parse_args()

    Path(args.out).mkdir(parents=True, exist_ok=True)
    df = load(args.csv)
    for name, cols in MEASURES.items():
        plot_measure(df, name, cols, args.out, args.last, args.min_sessions, args.best)


if __name__ == "__main__":
    main()
