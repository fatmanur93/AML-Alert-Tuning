"""The three alert rules with adjustable thresholds.

The heavy work (cleaning, windows, self-joins) is done by the SQL files. This module only
applies a threshold to their output, so the app can react to a slider straight away.
"""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

RAPID_SQL = """
SELECT i.customer_id,
       i.transaction_id,
       i.amount_gbp AS amount_in,
       SUM(o.amount_gbp) / i.amount_gbp AS share_all,
       COALESCE(SUM(o.amount_gbp) FILTER (WHERE o.counterparty_id <> 'SOLICITOR'), 0) / i.amount_gbp AS share_no_solicitor
FROM transactions AS i
JOIN transactions AS o
  ON  o.customer_id = i.customer_id
  AND o.direction = 'OUT'
  AND o.transaction_ts >  i.transaction_ts
  AND o.transaction_ts <= i.transaction_ts + INTERVAL 48 HOURS
WHERE i.direction = 'IN'
  AND i.amount_gbp >= 2000
GROUP BY i.customer_id, i.transaction_id, i.amount_gbp
"""


@dataclass(frozen=True)
class Settings:
    deposits: int = 3
    share_out: float = 0.7
    ignore_solicitor: bool = False
    senders: int = 7
    min_total: int = 0


ORIGINAL = Settings()
TUNED = Settings(share_out=0.5, ignore_solicitor=True, min_total=1500)


def activity(con) -> dict[str, pd.DataFrame]:
    """Read the activity tables once, after the SQL files have run."""
    return {
        "structuring": con.execute("SELECT customer_id, deposits_7d FROM structuring_activity").df(),
        "rapid": con.execute(RAPID_SQL).df(),
        "senders": con.execute("SELECT customer_id, senders_7d, amount_7d FROM many_senders_activity").df(),
    }


def alerts(act: dict[str, pd.DataFrame], s: Settings) -> dict[str, set[int]]:
    """Customers alerted by each rule."""
    st, ra, ms = act["structuring"], act["rapid"], act["senders"]
    share = ra["share_no_solicitor"] if s.ignore_solicitor else ra["share_all"]
    return {
        "Structuring": set(st.loc[st["deposits_7d"] >= s.deposits, "customer_id"]),
        "Rapid movement": set(ra.loc[share >= s.share_out, "customer_id"]),
        "Many senders": set(ms.loc[(ms["senders_7d"] >= s.senders) & (ms["amount_7d"] >= s.min_total), "customer_id"]),
    }


def score(alerted: set[int], suspicious: set[int]) -> dict[str, float]:
    found = len(alerted & suspicious)
    return {
        "alerted": len(alerted),
        "found": found,
        "missed": len(suspicious) - found,
        "false_alarms": len(alerted) - found,
        "precision": found / len(alerted) if alerted else 0.0,
        "recall": found / len(suspicious),
    }
