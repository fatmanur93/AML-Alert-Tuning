"""Create a synthetic retail and small-business payments dataset.

Everything here is invented. A small share of customers is given behaviour that
follows known money-laundering patterns, and some ordinary customers are given
behaviour that looks similar, so that the rules produce false positives.
"""
from pathlib import Path

import numpy as np
import pandas as pd

DATA = Path(__file__).resolve().parents[1] / "data"
START = pd.Timestamp("2026-01-01")
DAYS = 181
N_CUSTOMERS = 3000


def generate(seed: int = 42) -> tuple[pd.DataFrame, pd.DataFrame]:
    rng = np.random.default_rng(seed)
    ids = np.arange(1, N_CUSTOMERS + 1)
    ctype = rng.choice(["Personal", "Business"], N_CUSTOMERS, p=[0.85, 0.15])
    income = np.where(
        ctype == "Personal",
        rng.lognormal(7.75, 0.45, N_CUSTOMERS),
        rng.lognormal(9.6, 0.7, N_CUSTOMERS),
    ).round(2)

    # Hidden behaviour of each customer. "normal_*" groups are innocent look-alikes.
    group = np.full(N_CUSTOMERS, "normal", dtype=object)
    order = rng.permutation(N_CUSTOMERS)
    sizes = {
        "structuring": 25, "mule": 30, "collector": 20, "quiet": 15,
        "normal_cash_shop": 45, "normal_house_move": 40, "normal_club": 25,
    }
    pos = 0
    for name, size in sizes.items():
        group[order[pos:pos + size]] = name
        pos += size
    ctype[group == "normal_cash_shop"] = "Business"

    rows: list[tuple] = []

    def add(cust, day, direction, channel, amount, party, country="GB"):
        hour = float(np.clip(rng.normal(13, 4), 0, 23.9))
        ts = START + pd.Timedelta(days=float(int(day)), hours=hour)
        rows.append((int(cust), ts.floor("s"), direction, channel, round(float(amount), 2), party, country))

    def person():
        return f"P{rng.integers(1, 60000):05d}"

    for c, t, inc, g in zip(ids, ctype, income, group):
        # Ordinary life: regular income, spending, occasional cash and transfers abroad.
        for m in range(6):
            if t == "Personal":
                add(c, m * 30 + 27, "IN", "Faster Payment", inc * rng.normal(1, 0.03), f"EMPLOYER{c}")
            else:
                for _ in range(rng.integers(3, 9)):
                    add(c, rng.integers(m * 30, m * 30 + 30), "IN", "Faster Payment", inc * rng.uniform(0.08, 0.3), person())
        for _ in range(rng.integers(12, 40)):
            add(c, rng.integers(0, DAYS), "OUT", rng.choice(["Card", "Faster Payment"], p=[0.75, 0.25]),
                min(rng.lognormal(3.8, 1.0), inc), person())
        for _ in range(rng.poisson(1.2)):
            add(c, rng.integers(0, DAYS), "IN", "Cash", rng.lognormal(5.2, 0.8), "CASH")
        for _ in range(rng.poisson(0.8)):
            add(c, rng.integers(0, DAYS), rng.choice(["IN", "OUT"]), "International", rng.lognormal(6.0, 0.9),
                person(), rng.choice(["ES", "FR", "TR", "US", "IN", "PL"]))

        s = int(rng.integers(20, DAYS - 25))
        if g == "structuring":  # several cash deposits kept just under 10,000
            for _ in range(rng.integers(3, 9)):
                add(c, s + rng.integers(0, 9), "IN", "Cash", rng.uniform(7600, 9990), "CASH")
        elif g == "normal_cash_shop":  # shops, restaurants: large takings, some near 10,000
            for d in range(int(rng.integers(0, 7)), DAYS, 7):
                add(c, d, "IN", "Cash", max(300, rng.normal(6300, 1900)), "CASH")
        elif g == "mule":  # money arrives and leaves almost at once
            for k in range(rng.integers(1, 4)):
                day, amt = s + k * 6, rng.uniform(2500, 14000)
                add(c, day, "IN", "Faster Payment", amt, person())
                for _ in range(rng.integers(1, 4)):
                    add(c, day + rng.integers(0, 3), "OUT", "Faster Payment", amt * rng.uniform(0.25, 0.5), person())
        elif g == "normal_house_move":  # deposit arrives, then goes to a solicitor
            amt = rng.uniform(8000, 60000)
            add(c, s, "IN", "Faster Payment", amt, person())
            add(c, s + rng.integers(0, 6), "OUT", "Faster Payment", amt * rng.uniform(0.9, 1), "SOLICITOR")
        elif g == "collector":  # many unrelated senders in a short period
            for _ in range(rng.integers(8, 22)):
                add(c, s + rng.integers(0, 9), "IN", "Faster Payment", rng.uniform(150, 1200), person())
            add(c, s + 11, "OUT", "International", rng.uniform(3000, 8000), person(), "AE")
        elif g == "normal_club":  # sports clubs, group gifts, school trips
            for _ in range(rng.integers(6, 18)):
                add(c, s + rng.integers(0, 14), "IN", "Faster Payment", rng.uniform(20, 250), person())
        elif g == "quiet":  # suspicious, but too slow and small for these rules
            for k in range(6):
                add(c, s + k * 4, "IN", "Cash", rng.uniform(1500, 4000), "CASH")

    tx = pd.DataFrame(rows, columns=["customer_id", "transaction_ts", "direction", "channel", "amount_gbp", "counterparty_id", "country"])
    tx = tx.sort_values("transaction_ts", kind="stable").reset_index(drop=True)
    tx.insert(0, "transaction_id", [f"T{i:07d}" for i in range(1, len(tx) + 1)])

    # Real extracts are never clean: add repeated rows, blank countries and mixed case.
    dup = tx.sample(400, random_state=seed)
    tx.loc[tx.sample(250, random_state=seed + 1).index, "country"] = None
    low = tx.sample(300, random_state=seed + 2).index
    tx.loc[low, "channel"] = tx.loc[low, "channel"].str.lower()
    tx = pd.concat([tx, dup]).sort_values("transaction_ts", kind="stable")

    customers = pd.DataFrame({
        "customer_id": ids, "customer_type": ctype, "declared_monthly_income_gbp": income,
        "is_suspicious": np.isin(group, ["structuring", "mule", "collector", "quiet"]).astype(int),
        "behaviour": group,
    })
    return customers, tx


if __name__ == "__main__":
    DATA.mkdir(exist_ok=True)
    customers, tx = generate()
    customers.to_csv(DATA / "customers.csv", index=False)
    tx.to_csv(DATA / "transactions.csv", index=False)
    print(f"{len(customers):,} customers and {len(tx):,} transaction rows written to {DATA}")
