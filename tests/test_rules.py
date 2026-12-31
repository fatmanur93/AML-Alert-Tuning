"""Small hand-made cases where the right answer is known."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from run_analysis import connect, run_all  # noqa: E402

CUSTOMERS = pd.DataFrame({
    "customer_id": [1, 2, 3, 4], "customer_type": ["Personal"] * 4,
    "declared_monthly_income_gbp": [2000.0] * 4, "is_suspicious": [1, 0, 1, 0],
    "behaviour": ["structuring", "normal", "mule", "normal"],
})
ROWS = [
    ("T1", 1, "2026-01-01 10:00", "IN", "Cash", 9500.0, "CASH", "GB"),
    ("T2", 1, "2026-01-03 10:00", "IN", "cash", 9400.0, "CASH", "GB"),
    ("T3", 1, "2026-01-05 10:00", "IN", "Cash", 9300.0, "CASH", None),
    ("T3", 1, "2026-01-05 10:00", "IN", "Cash", 9300.0, "CASH", None),  # duplicate
    ("T4", 2, "2026-01-01 10:00", "IN", "Cash", 9500.0, "CASH", "GB"),
    ("T5", 2, "2026-01-20 10:00", "IN", "Cash", 9500.0, "CASH", "GB"),
    ("T6", 2, "2026-02-20 10:00", "IN", "Cash", 9500.0, "CASH", "GB"),
    ("T7", 3, "2026-01-01 10:00", "IN", "Faster Payment", 5000.0, "P1", "GB"),
    ("T8", 3, "2026-01-02 10:00", "OUT", "Faster Payment", 4500.0, "P2", "GB"),
    ("T9", 4, "2026-01-01 10:00", "IN", "Faster Payment", 5000.0, "P1", "GB"),
    ("T10", 4, "2026-01-09 10:00", "OUT", "Faster Payment", 4500.0, "P2", "GB"),
]
COLS = ["transaction_id", "customer_id", "transaction_ts", "direction", "channel", "amount_gbp", "counterparty_id", "country"]


def test_rules_and_cleaning():
    con = connect(CUSTOMERS, pd.DataFrame(ROWS, columns=COLS))
    run_all(con)
    ids = lambda view: [r[0] for r in con.execute(f"SELECT customer_id FROM {view} ORDER BY 1").fetchall()]
    assert con.execute("SELECT COUNT(*) FROM transactions").fetchone()[0] == 10
    assert ids("alerts_structuring") == [1]      # 2 has three deposits, but weeks apart
    assert ids("alerts_rapid_movement") == [3]   # 4 sends the money on after eight days
    assert ids("alerts_many_senders") == []


def test_app_rules_match_the_sql():
    """The app's adjustable rules must give the same counts as 09_tuned_rules.sql."""
    from generate_data import generate
    from rules import ORIGINAL, TUNED, activity, alerts, score

    customers, tx = generate(42)
    con = connect(customers, tx)
    sql = run_all(con)["09_tuned_rules"].set_index("version")
    act = activity(con)
    suspicious = set(customers.loc[customers["is_suspicious"] == 1, "customer_id"])
    for name, settings in [("Original", ORIGINAL), ("Tuned", TUNED)]:
        got = score(set().union(*alerts(act, settings).values()), suspicious)
        assert got["alerted"] == sql.loc[name, "customers_alerted"]
        assert got["found"] == sql.loc[name, "truly_suspicious"]
        assert got["false_alarms"] == sql.loc[name, "false_positives"]
