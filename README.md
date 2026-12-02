# Blood pressure charts

Box-and-whisker plots of home blood pressure readings, grouped by year, recreating the earlier MATLAB `boxplot` charts.

- **Box:** interquartile range (25th to 75th percentile), blue
- **Line:** median, red
- **Whiskers:** furthest reading within 1.5 × IQR of the box
- **Red +:** outliers beyond the whiskers
- **last 3:** the three most recent measurement sessions
- **Green box (right of each year):** "best" reading per session, the lowest of the up-to-three readings, with the yearly medians joined by a green line

The best-reading overlay is there because the first reading of a session tends to be the highest. Across the 50 sessions with three readings, reading 1 averages 127/73 and reading 3 averages 122/70, and reading 3 is the lowest systolic reading in about two-thirds of sessions. Systolic and diastolic minimums are picked independently, so the lowest systolic and lowest diastolic can come from different readings in the same session.

Each session has up to three readings; every reading counts as a data point. Quartiles use MATLAB's percentile definition so the boxes match the old charts. Years with only one session (2022) are folded into the year before, shown as "2021-22".

## Systolic

![Systolic](charts/systolic.png)

## Diastolic

![Diastolic](charts/diastolic.png)

## Updating

1. Add new rows to [`data/blood_pressure.csv`](data/blood_pressure.csv) (exported from the "Greg Blood pressure" tab of the Health Data sheet, dates as `YYYY-MM-DD`).
2. Run:

```sh
pip install -r requirements.txt
python bp_boxplots.py
```

Options: `--best lowest|last|none` picks the overlay (lowest reading per session, the last reading per session, or no overlay). `--last N` sets the size of the recent box (0 hides it), `--min-sessions N` sets when a sparse year is merged, `--csv` and `--out` change input and output paths.
