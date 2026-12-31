"""AML Alert Tuning: interactive app.

Run locally:  streamlit run app/streamlit_app.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from generate_data import generate  # noqa: E402
from rules import ORIGINAL, TUNED, Settings, activity, alerts, score  # noqa: E402
from run_analysis import connect, run_all  # noqa: E402

FOUND, FALSE, INK, MUTED, GRID = "#2a78d6", "#eb6834", "#14213a", "#56627a", "#e3e8ef"
BEHAVIOUR = {
    "structuring": "Structuring: cash kept just under £10,000",
    "collector": "Collector: paid by many strangers",
    "mule": "Mule: money arrives and leaves quickly",
    "quiet": "Quiet: slow, small cash deposits",
    "normal_club": "Sports club or group collection",
    "normal_house_move": "House move",
    "normal_cash_shop": "Shop that takes cash",
    "normal": "Everyone else",
}

st.set_page_config(page_title="AML Alert Tuning", page_icon="🔎", layout="wide")
st.markdown(
    """<style>
    .block-container {max-width: 1180px; padding-top: 3.5rem;}
    .lead {font-size: 1.15rem; line-height: 1.55; color: #56627a; max-width: 46rem; margin: -.4rem 0 1.2rem;}
    .panel h4 {margin: 0; padding: 0; font-size: 1.1rem;}
    .panel p {margin: .15rem 0 .7rem; color: #56627a;}
    .dots {display: grid; grid-template-columns: repeat(15, 1fr); gap: 5px; max-width: 420px;}
    .dots i {aspect-ratio: 1; border-radius: 50%; display: block; box-sizing: border-box;}
    .f {background: #2a78d6;} .m {border: 2px solid #9fb0c6;} .x {background: #eb6834;}
    .row {margin-top: 1rem; font-weight: 600; margin-bottom: .45rem;}
    .key {display: flex; flex-wrap: wrap; gap: .4rem 1.4rem; margin: .2rem 0 1.2rem;}
    .key span {display: inline-flex; align-items: center; gap: .45rem;}
    .key i {width: 13px; height: 13px; border-radius: 50%; box-sizing: border-box;}
    </style>""",
    unsafe_allow_html=True,
)


@st.cache_resource(show_spinner="Creating the payments and running the SQL rules...")
def load():
    customers, tx = generate(42)
    con = connect(customers, tx)
    results = run_all(con)
    timelines = con.execute(
        "SELECT customer_id, transaction_ts, direction, channel, amount_gbp, counterparty_id FROM transactions ORDER BY transaction_ts"
    ).df()
    return customers, results, activity(con), timelines


customers, results, act, timelines = load()
suspicious = set(customers.loc[customers["is_suspicious"] == 1, "customer_id"])


def evaluate(settings: Settings):
    by_rule = alerts(act, settings)
    everyone = set().union(*by_rule.values())
    return by_rule, everyone, score(everyone, suspicious)


def dots(s: dict) -> str:
    return (
        f'<div class="row">{s["found"]} of {len(suspicious)} suspicious customers found</div>'
        f'<div class="dots" role="img" aria-label="{s["found"]} found, {s["missed"]} missed">'
        + '<i class="f"></i>' * s["found"] + '<i class="m"></i>' * s["missed"] + "</div>"
        f'<div class="row">{s["false_alarms"]} false alarms</div>'
        f'<div class="dots" role="img" aria-label="{s["false_alarms"]} false alarms">'
        + '<i class="x"></i>' * s["false_alarms"] + "</div>"
    )


def panel(title: str, text: str, s: dict) -> None:
    st.markdown(f'<div class="panel"><h4>{title}</h4><p>{text}</p>{dots(s)}</div>', unsafe_allow_html=True)


KEY = (
    '<div class="key"><span><i class="f"></i>Suspicious, found</span><span><i class="m"></i>Suspicious, missed</span>'
    '<span><i class="x"></i>Ordinary customer, false alarm</span></div>'
)


def style(fig: go.Figure, height: int) -> go.Figure:
    fig.update_layout(
        height=height, margin=dict(l=10, r=10, t=10, b=10), plot_bgcolor="white", paper_bgcolor="white",
        font=dict(color=INK, size=14), hoverlabel=dict(bgcolor="white", font_color=INK),
        legend=dict(orientation="h", y=1.12, x=0, title=None),
    )
    return fig


_, _, before = evaluate(ORIGINAL)
_, _, after = evaluate(TUNED)

st.title("Can simple rules spot money laundering without flagging everyone?")
st.markdown(
    '<p class="lead">Three SQL rules check 3,000 invented bank customers. 90 of them are suspicious. '
    "Every false alarm is an ordinary customer that an investigator has to review for nothing.</p>",
    unsafe_allow_html=True,
)

tab_result, tab_try, tab_pairs, tab_missed, tab_sql = st.tabs(
    ["Result", "Tune the rules", "Look-alikes", "What is missed", "SQL and data checks"]
)

with tab_result:
    st.subheader(
        f"Tuning cut false alarms from {before['false_alarms']} to {after['false_alarms']} "
        f"and found {after['found'] - before['found']} more suspicious customers"
    )
    st.markdown(KEY, unsafe_allow_html=True)
    left, right = st.columns(2, gap="large")
    with left:
        panel("Original rules", "One dot is one customer.", before)
    with right:
        panel("Tuned rules", "Same customers, adjusted rules.", after)

    st.markdown("<div style='height:1rem'></div>", unsafe_allow_html=True)
    st.subheader("What changed")
    st.markdown(
        """
- **Rapid movement:** alert when 50% of a large payment leaves within 48 hours, not 70%, because mules often split the money. Payments to a solicitor no longer count, because house moves caused most of this rule's false alarms.
- **Many senders:** the payments must also add up to £1,500, so small club collections do not alert.
- **Structuring:** no change. It found all 25 customers with no false alarms.
"""
    )
    fresh = pd.read_csv(ROOT / "reports" / "tables" / "fresh_data_check.csv").groupby("version").sum(numeric_only=True).astype(int)
    st.subheader("Does it hold on new data?")
    st.markdown(
        f"On five new datasets that were not used for tuning, false alarms fell from "
        f"**{fresh.loc['Original', 'false_positives']}** to **{fresh.loc['Tuned', 'false_positives']}**, and the rules found "
        f"**{fresh.loc['Tuned', 'truly_suspicious']}** suspicious customers instead of **{fresh.loc['Original', 'truly_suspicious']}** (out of 450)."
    )
    st.info(
        "All customers and payments are synthetic, and the suspicious patterns were written into the data. "
        "Real results would be weaker. Ignoring every payment to a solicitor would also be risky in practice, "
        "because property is a known laundering route."
    )

with tab_try:
    st.subheader("Move a threshold and see who gets flagged")

    def preset(s: Settings):
        st.session_state.update(
            deposits=s.deposits, share=int(s.share_out * 100), solicitor=s.ignore_solicitor, senders=s.senders, total=s.min_total
        )

    if "deposits" not in st.session_state:
        preset(ORIGINAL)
    controls, picture = st.columns([1, 1.15], gap="large")
    with controls:
        a, b = st.columns(2)
        a.button("Original rules", on_click=preset, args=(ORIGINAL,), width="stretch")
        b.button("Tuned rules", on_click=preset, args=(TUNED,), width="stretch")
        st.markdown("**Structuring**")
        st.slider("Cash deposits of £7,500 to £9,999 in 7 days, at least", 1, 6, key="deposits")
        st.markdown("**Rapid movement**")
        st.slider("Share of a large payment that leaves in 48 hours, at least", 30, 95, step=5, format="%d%%", key="share")
        st.checkbox("Ignore payments to a solicitor", key="solicitor")
        st.markdown("**Many senders**")
        st.slider("Different payers in 7 days, at least", 4, 12, key="senders")
        st.slider("Total received from them, at least", 0, 3000, step=250, format="£%d", key="total")
    ss = st.session_state
    mine = Settings(ss.deposits, ss.share / 100, ss.solicitor, ss.senders, ss.total)
    by_rule, _, now = evaluate(mine)
    with picture:
        m1, m2, m3 = st.columns(3)
        m1.metric("Suspicious found", now["found"], now["found"] - before["found"], help="Change is measured against the original rules.")
        m2.metric("False alarms", now["false_alarms"], now["false_alarms"] - before["false_alarms"], delta_color="inverse")
        m3.metric("Alerts that are right", f"{now['precision']:.0%}", help="Precision: suspicious customers divided by all alerted customers.")
        st.markdown(f'<div class="panel">{dots(now)}</div>', unsafe_allow_html=True)
        st.markdown(KEY, unsafe_allow_html=True)
    st.markdown("**Alerts by rule**")
    st.dataframe(
        pd.DataFrame(
            [{"Rule": r, "Customers alerted": len(c), "Suspicious": len(c & suspicious), "False alarms": len(c - suspicious)} for r, c in by_rule.items()]
        ),
        hide_index=True, width="stretch",
    )
    st.caption("A customer can trigger more than one rule, so the rows can add up to more than the total above.")

with tab_pairs:
    st.subheader("Why this is hard: ordinary customers can look suspicious")
    kind = dict(zip(customers["customer_id"], customers["behaviour"]))
    st_act = act["structuring"]
    personal = set(customers.loc[customers["customer_type"] == "Personal", "customer_id"])
    ra = act["rapid"]
    ra = ra[ra["customer_id"].isin(personal) & (ra["amount_in"] < 16000)]

    def first(ids, behaviour):
        return next(i for i in sorted(set(ids)) if kind[i] == behaviour)

    pairs = {
        "Large cash deposits": (
            (first(st_act.loc[st_act["deposits_7d"].between(5, 6), "customer_id"], "structuring"), "Suspicious: structuring", FOUND),
            (first(st_act.loc[st_act["deposits_7d"] == 2, "customer_id"], "normal_cash_shop"), "Ordinary: a shop paying in its takings", FALSE),
            "The shop also pays in thousands of pounds in cash, but at a steady weekly pace. The structuring customer makes several deposits "
            "within days, all kept below £10,000. That is why the rule counts deposits in a 7-day window.",
        ),
        "Money in, then out": (
            (first(ra.loc[ra["share_no_solicitor"] > 0.7, "customer_id"], "mule"), "Suspicious: money mule", FOUND),
            (first(ra.loc[ra["share_all"] > 0.7, "customer_id"], "normal_house_move"), "Ordinary: a house move", FALSE),
            "Both customers receive a large payment and send most of it on within two days. The pattern looks the same. "
            "The difference is who receives the money: the house mover pays a solicitor. Bars above the line are money in, bars below are money out.",
        ),
    }
    choice = st.radio("Compare", list(pairs), horizontal=True, label_visibility="collapsed")
    sus, ordinary, text = pairs[choice]
    st.markdown(text)
    for cust, title, colour in (sus, ordinary):
        t = timelines[timelines["customer_id"] == cust]
        t = t[(t["channel"] == "Cash") & (t["direction"] == "IN")] if choice.startswith("Large") else t[t["amount_gbp"] >= 1500]
        fig = go.Figure()
        for way, name, sign, opacity in (("IN", "Money in", 1, 1), ("OUT", "Money out", -1, 0.45)):
            p = t[t["direction"] == way]
            if p.empty:
                continue
            fig.add_bar(
                x=p["transaction_ts"], y=p["amount_gbp"] * sign, name=name, marker=dict(color=colour, opacity=opacity),
                width=1000 * 60 * 60 * 24 * 1.1, customdata=p[["amount_gbp", "counterparty_id"]],
                hovertemplate="%{x|%d %b, %H:%M}<br>" + name + ": £%{customdata[0]:,.0f}<br>Other party: %{customdata[1]}<extra></extra>",
            )
        if choice.startswith("Large"):
            top = 10000
            fig.add_hline(y=10000, line=dict(color=MUTED, width=1, dash="dot"))
        else:
            top = int(-(-timelines.loc[timelines["customer_id"].isin([sus[0], ordinary[0]]) & (timelines["amount_gbp"] >= 1500), "amount_gbp"].max() // 5000) * 5000)
        ticks = list(range(0 if choice.startswith("Large") else -top, top + 1, 5000))
        fig.add_hline(y=0, line=dict(color="#9fb0c6", width=1))
        fig.update_xaxes(range=["2025-12-28", "2026-07-04"], showgrid=False, tickformat="%b", dtick="M1")
        fig.update_yaxes(gridcolor=GRID, tickvals=ticks, ticktext=[f"£{abs(v):,}" for v in ticks], range=[ticks[0] * 1.04, top * 1.04], zeroline=False)
        st.markdown(f"**{title}**")
        fig = style(fig, 250)
        fig.update_layout(barmode="overlay", showlegend=False)
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False}, key=f"pair{cust}")

with tab_missed:
    st.subheader("No rule catches slow, small deposits")
    version = st.radio("Rules", ["Original", "Tuned"], index=1, horizontal=True)
    _, alerted, _ = evaluate(ORIGINAL if version == "Original" else TUNED)
    g = customers.assign(alerted=customers["customer_id"].isin(alerted)).groupby("behaviour").agg(
        n=("alerted", "size"), hit=("alerted", "sum"), sus=("is_suspicious", "max")
    )
    g["pct"] = g["hit"] / g["n"]
    g = g.loc[[b for b in BEHAVIOUR if b in g.index]][::-1]
    fig = go.Figure()
    for flag, name, colour in ((1, "Suspicious", FOUND), (0, "Ordinary", FALSE)):
        p = g[g["sus"] == flag]
        fig.add_bar(
            y=[BEHAVIOUR[b] for b in p.index], x=p["pct"], orientation="h", name=name, marker=dict(color=colour, cornerradius=4), width=0.55,
            text=[f" {h} of {n:,}" for h, n in zip(p["hit"], p["n"])], textposition="outside", textfont=dict(color=INK), cliponaxis=False,
            hovertemplate="%{y}<br>%{x:.0%} alerted<extra></extra>",
        )
    fig.update_xaxes(range=[0, 1.14], tickformat=".0%", tickvals=[0, .25, .5, .75, 1], gridcolor=GRID, title="Share of the group that was alerted")
    fig.update_yaxes(categoryorder="array", categoryarray=[BEHAVIOUR[b] for b in g.index])
    st.plotly_chart(style(fig, 430), width="stretch", config={"displayModeBar": False})
    st.markdown(
        "The 15 quiet customers pay in £1,500 to £4,000 in cash every few days. Each deposit is too small for the structuring rule. "
        "The next step would be a monthly rule that compares each customer with their own usual behaviour."
    )

with tab_sql:
    st.subheader("Checks before any rule runs")
    q = results["01_data_quality"].iloc[0].astype(int)
    st.dataframe(
        pd.DataFrame(
            [
                ("Rows in the extract", q["total_rows"], ""),
                ("Duplicate rows", q["duplicate_rows"], "Removed, one row kept per transaction"),
                ("Missing country", q["missing_country"], "Marked as UNKNOWN"),
                ("Channel in the wrong case", q["channel_wrong_case"], "Made consistent"),
                ("Amounts of zero or less", q["non_positive_amounts"], "None found"),
                ("Payments with no matching customer", q["no_matching_customer"], "None found"),
            ],
            columns=["Check", "Rows", "Action"],
        ),
        hide_index=True, width="stretch",
        column_config={"Rows": st.column_config.NumberColumn(format="localized")},
    )
    st.subheader("The SQL")
    files = {p.stem[3:].replace("_", " ").capitalize(): p for p in sorted((ROOT / "sql").glob("*.sql"))}
    st.code(files[st.selectbox("File", list(files), index=2)].read_text(), language="sql")

st.divider()
st.caption("Built with SQL (DuckDB), Python, Plotly and Streamlit. All data is synthetic.")
