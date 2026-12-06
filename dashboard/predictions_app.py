"""Streamlit dashboard for the nightly 20+ points predictions.

Run from the project root:
    streamlit run dashboard/predictions_app.py

Reads the `predictions` table (filled by scripts/predict_tonight.py and graded by scripts/grade_predictions.py).
Uses the local database, or DATABASE_URL if set.
"""
import os

import pandas as pd
import psycopg
import streamlit as st

from pdf_report import build_day_pdf

st.set_page_config(page_title="20+ points predictions", layout="wide")

QUERY = """
    select p.game_date, p.game_id, pl.full_name as player, t.abbreviation as team, o.abbreviation as opp,
           p.prior_5_avg_pts, p.prior_5_avg_min, p.p20, p.predicted_20_plus, p.locked_before_tipoff,
           p.locked_at, p.tipoff, p.actual_pts, p.played, p.correct, p.graded_at, p.model_version
    from predictions as p
    inner join players as pl on pl.player_id = p.player_id
    inner join teams as t on t.team_id = p.team_id
    inner join teams as o on o.team_id = p.opponent_team_id
    order by p.game_date desc, p.p20 desc
"""


# Streamlit reruns this whole file on every click. cache_data keeps the query result for 60 seconds
# so a click does not hit the database again every time.
@st.cache_data(ttl=60)
def load_predictions():
    with psycopg.connect(os.environ.get("DATABASE_URL", "dbname=nba_project")) as conn:
        cur = conn.execute(QUERY)
        df = pd.DataFrame(cur.fetchall(), columns=[c.name for c in cur.description])
    for col in ("prior_5_avg_pts", "prior_5_avg_min", "p20"):
        df[col] = df[col].astype(float)       # Postgres NUMERIC arrives as Decimal
    return df


def result_label(row):
    if row["graded_at"] is pd.NaT or pd.isna(row["graded_at"]):
        return "pending"
    if not row["played"]:
        return "DNP"
    return "✅ True" if row["correct"] else "❌ False"


st.title("Will they score 20+?")
st.caption(
    "Each prediction is stored before the game from the player's previous 5 games, then graded after. "
    "**True** means the model's call was right (20+ if the chance is 50% or more). "
    "**DNP** means the player did not play, so it is not counted."
)

df = load_predictions()
if df.empty:
    st.info("No predictions yet. Run `python scripts/predict_tonight.py` first.")
    st.stop()

df["result"] = df.apply(result_label, axis=1)
df["pick"] = df["predicted_20_plus"].map({True: "20+", False: "under 20"})
df["locked"] = df["locked_before_tipoff"].map({True: "before tip-off", False: "after tip-off"})

with st.sidebar:
    day = st.selectbox("Game date", sorted(df["game_date"].unique(), reverse=True))
    only_picks = st.checkbox("Only players picked for 20+", value=False)
    if st.button("Refresh"):
        st.cache_data.clear()
        st.rerun()
    st.caption(f"Model: {df['model_version'].iloc[0]}")

night = df[df["game_date"] == day]
graded = night[night["result"].isin(["✅ True", "❌ False"])]
hits = int((graded["result"] == "✅ True").sum())

a, b, c, d = st.columns(4)
a.metric("Players predicted", len(night))
b.metric("Picked 20+", int(night["predicted_20_plus"].sum()))
c.metric("Locked before tip-off", f"{int(night['locked_before_tipoff'].sum())} of {len(night)}")
d.metric("Correct", f"{hits} of {len(graded)}" if len(graded) else "pending",
         f"{hits / len(graded):.0%}" if len(graded) else None, delta_color="off")

late = night[~night["locked_before_tipoff"]]
if len(late):
    st.warning(
        f"{len(late)} predictions were stored after their game had started. Their inputs only use earlier games, "
        "but they were not locked in time, so treat them with less trust."
    )

# PDF of the selected day (the whole night, not just the filtered table). Built only when the page renders.
st.download_button(
    "Download this day as PDF",
    data=build_day_pdf(night, day),
    file_name=f"predictions_{day}.pdf",
    mime="application/pdf",
)

shown = night[night["predicted_20_plus"]] if only_picks else night
st.dataframe(
    shown[["player", "team", "opp", "prior_5_avg_pts", "p20", "pick", "result", "actual_pts", "locked"]],
    hide_index=True,
    width="stretch",
    column_config={
        "player": "Player",
        "team": "Team",
        "opp": "Vs",
        "prior_5_avg_pts": st.column_config.NumberColumn("Last-5 avg pts", format="%.1f"),
        "p20": st.column_config.ProgressColumn("Chance of 20+", min_value=0.0, max_value=1.0, format="percent"),
        "pick": "Pick",
        "result": "Result",
        "actual_pts": st.column_config.NumberColumn("Actual pts"),
        "locked": "Locked",
    },
)

st.divider()
st.subheader("All nights so far")
all_graded = df[df["result"].isin(["✅ True", "❌ False"])]
if all_graded.empty:
    st.write("Nothing has been graded yet. The confirm run grades a night once all its games are Final.")
else:
    by_day = all_graded.groupby("game_date").agg(graded=("correct", "size"), correct=("correct", "sum"))
    by_day["accuracy"] = by_day["correct"] / by_day["graded"]
    left, right = st.columns(2)
    with left:
        st.markdown("**Accuracy by night**")
        st.bar_chart(by_day["accuracy"], y_label="share correct")
        st.dataframe(by_day, width="stretch")
    with right:
        st.markdown("**Calibration:** when it says X%, how often does it happen?")
        buckets = pd.cut(all_graded["p20"], [0, 0.1, 0.25, 0.5, 0.75, 0.9, 1.0])
        calib = all_graded.assign(scored_20=all_graded["actual_pts"] >= 20).groupby(buckets, observed=True).agg(
            players=("p20", "size"), predicted=("p20", "mean"), actual=("scored_20", "mean")).round(3)
        calib.index = calib.index.astype(str)
        st.bar_chart(calib[["predicted", "actual"]], y_label="chance of 20+")
        st.dataframe(calib, width="stretch")
        if len(all_graded) < 100:
            st.caption(f"Only {len(all_graded)} graded players so far, so these buckets are noisy.")
