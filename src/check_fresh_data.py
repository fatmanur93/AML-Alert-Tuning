"""Compare the original and tuned rules on five datasets that were not used for tuning."""
from pathlib import Path

import pandas as pd

from generate_data import generate
from run_analysis import connect, run_all

OUT = Path(__file__).resolve().parents[1] / "reports" / "tables" / "fresh_data_check.csv"
SEEDS = [7, 8, 9, 10, 11]

if __name__ == "__main__":
    parts = [run_all(connect(*generate(seed)))["09_tuned_rules"].assign(dataset=i) for i, seed in enumerate(SEEDS, 1)]
    df = pd.concat(parts)[["dataset", "version", "customers_alerted", "truly_suspicious", "false_positives"]]
    df.to_csv(OUT, index=False)
    print(df.to_string(index=False), "\n", df.groupby("version").sum(numeric_only=True))
