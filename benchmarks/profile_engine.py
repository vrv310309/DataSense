"""Reproducible baseline for deciding whether a faster dataframe engine is needed.

Run: python benchmarks/profile_engine.py --rows 500000
This is a profiling aid, not a CI performance threshold.
"""
from __future__ import annotations

import argparse
import platform
from time import perf_counter

import numpy as np
import pandas as pd

from datasense.engine import column_profile, outlier_report, quality_summary, top_correlations


def timed(label, operation):
    started = perf_counter()
    result = operation()
    elapsed = perf_counter() - started
    print(f"{label:24s} {elapsed:8.3f}s")
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--rows", type=int, default=250_000)
    args = parser.parse_args()
    if args.rows < 10:
        parser.error("--rows must be at least 10")

    rng = np.random.default_rng(42)
    frame = pd.DataFrame({
        "revenue": rng.lognormal(4.0, 0.8, args.rows),
        "cost": rng.lognormal(3.4, 0.7, args.rows),
        "units": rng.integers(1, 100, args.rows),
        "discount": rng.uniform(0, 0.4, args.rows),
        "region": rng.choice(["north", "south", "east", "west"], args.rows),
    })
    frame.loc[rng.choice(args.rows, max(1, args.rows // 100), replace=False), "revenue"] = np.nan

    print(f"Python: {platform.python_version()} | pandas: {pd.__version__} | rows: {len(frame):,}")
    timed("Quality summary", lambda: quality_summary(frame))
    timed("Column profile", lambda: column_profile(frame))
    timed("Top correlations", lambda: top_correlations(frame))
    timed("IQR anomaly scan", lambda: outlier_report(frame, "IQR"))


if __name__ == "__main__":
    main()
