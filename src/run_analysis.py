"""Run the SQL files in order and save the result tables."""
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ["01_data_quality", "06_rule_performance", "07_threshold_tuning", "08_who_is_missed", "09_tuned_rules"]


def connect(customers, transactions) -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    con.register("customers_df", customers)
    con.register("transactions_df", transactions)
    con.execute("CREATE TABLE customers AS SELECT * FROM customers_df")
    con.execute("CREATE TABLE raw_transactions AS SELECT * REPLACE (CAST(transaction_ts AS TIMESTAMP) AS transaction_ts) FROM transactions_df")
    return con


def run_all(con) -> dict:
    out = {}
    for path in sorted((ROOT / "sql").glob("*.sql")):
        result = con.execute(path.read_text())
        if path.stem in RESULTS:
            out[path.stem] = result.df()
    return out


if __name__ == "__main__":
    import pandas as pd

    con = connect(pd.read_csv(ROOT / "data" / "customers.csv"), pd.read_csv(ROOT / "data" / "transactions.csv"))
    tables = ROOT / "reports" / "tables"
    tables.mkdir(parents=True, exist_ok=True)
    for name, df in run_all(con).items():
        df.to_csv(tables / f"{name}.csv", index=False)
        print(f"\n{name}\n{df.to_string(index=False)}")
