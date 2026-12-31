# AML Alert Tuning with SQL

Can a few SQL rules find suspicious bank customers without flagging too many ordinary ones?

This case study builds three anti-money-laundering alert rules on 117,000 synthetic payment rows, measures how well they work, and tunes them.

**Live app:** [nur-aml-alert-tuning.streamlit.app](https://nur-aml-alert-tuning.streamlit.app)

[![The app: original and tuned rules compared](reports/figures/app_result.png)](https://nur-aml-alert-tuning.streamlit.app)

## Result

| Version | Customers alerted | Suspicious found (of 90) | False alarms | Precision | Recall |
| --- | --- | --- | --- | --- | --- |
| Original rules | 90 | 57 | 33 | 63.3% | 63.3% |
| Tuned rules | 82 | 62 | 20 | 75.6% | 68.9% |

On five freshly generated datasets, the tuned rules cut false alarms from 170 to 87 and found 307 suspicious customers instead of 296.

## The rules

| Rule | Looks for | SQL used |
| --- | --- | --- |
| Structuring | Three or more cash deposits of £7,500 to £9,999 within 7 days | Window function with a time range |
| Rapid movement | At least 70% of a large payment leaving within 48 hours | Self-join, `HAVING` |
| Many senders | Seven or more different payers within 7 days | Self-join, `COUNT(DISTINCT)` |

## The app

Move the thresholds and see at once how many suspicious customers are found and how many ordinary ones are flagged.

![The app: tuning the rules](reports/figures/app_tune.png)

Ordinary customers can look suspicious. The app compares a money mule with someone moving house, and a structuring customer with a shop paying in its takings.

![The app: a money mule and a house move](reports/figures/app_lookalikes.png)

No rule catches slow, small cash deposits, and the app shows that too.

![The app: what the rules miss](reports/figures/app_missed.png)

## Project structure

```
app/      Streamlit app
sql/      01 checks, 02 cleaning, 03-05 rules, 06-08 performance, 09 tuned rules
src/      data generator, SQL runner, adjustable rules, check on fresh data
tests/    hand-made cases with known answers, and the app's rules against the SQL
reports/  result tables and screenshots
```

## How to run

```bash
pip install -r requirements.txt
python src/generate_data.py
python src/run_analysis.py
python src/check_fresh_data.py
streamlit run app/streamlit_app.py
pytest
```

## Limits

- All data is synthetic, and the suspicious patterns were written into it. Results on real payments would be worse.
- The fresh datasets come from the same generator, so they test for luck, not real-world performance.
- Slow, small cash deposits are missed completely. They need a monthly rule compared with each customer's usual behaviour.
- Ignoring every payment to a solicitor would be risky in practice, because property is a known laundering route.

## Tools

SQL (DuckDB) · Python · pandas · Plotly · Streamlit · pytest
