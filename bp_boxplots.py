#!/usr/bin/env python3
"""Box-and-whisker plots of blood pressure readings, grouped by year.

Recreates the MATLAB `boxplot` charts: IQR boxes (blue), median line (red),
dashed whiskers out to the furthest reading within 1.5 x IQR, and outliers
beyond that as red '+' markers. A final "last 3" box shows the three most
recent measurement sessions.

Usage:
    python bp_boxplots.py [--csv data/blood_pressure.csv] [--out charts] [--last N] [--min-sessions N]
"""
import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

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


def plot_measure(df, name, cols, out_dir, last_n, min_sessions):
    stats = [
        matlab_stats(readings(g, cols), label)
        for label, g in year_groups(df, min_sessions)
    ]
    if last_n:
        stats.append(matlab_stats(readings(df.tail(last_n), cols), f"last {last_n}"))

    fig, ax = plt.subplots(figsize=(8.75, 6.56), dpi=100)
    ax.bxp(
        stats,
        widths=0.5,
        boxprops=dict(color="blue", linewidth=0.8),
        medianprops=dict(color="red", linewidth=0.8),
        whiskerprops=dict(color="black", linestyle=(0, (6, 4)), linewidth=0.8),
        capprops=dict(color="black", linewidth=0.8),
        flierprops=dict(marker="+", markeredgecolor="red", markersize=9, linestyle="none"),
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
    for s in stats:
        print(f"  {s['label']:>7}: median {s['med']:.1f}, IQR {s['q1']:.1f}-{s['q3']:.1f}, "
              f"outliers {s['fliers'].astype(int).tolist()}")


def main():
    here = Path(__file__).parent
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--csv", default=here / "data" / "blood_pressure.csv")
    ap.add_argument("--out", default=here / "charts")
    ap.add_argument("--last", type=int, default=3, help="sessions in the 'last N' box (0 to hide)")
    ap.add_argument("--min-sessions", type=int, default=2,
                    help="years with fewer sessions are merged into the previous year")
    args = ap.parse_args()

    Path(args.out).mkdir(parents=True, exist_ok=True)
    df = load(args.csv)
    for name, cols in MEASURES.items():
        plot_measure(df, name, cols, args.out, args.last, args.min_sessions)


if __name__ == "__main__":
    main()
