"""FitPulse dashboard. Run:  streamlit run app.py"""
import os
from datetime import datetime, timedelta, timezone
from html import escape

import altair as alt
import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv()
st.set_page_config(page_title="FitPulse", layout="wide")


@st.cache_resource  # one connection, reused on every rerun
def get_db():
    client = MongoClient(os.environ["MONGODB_URI"], tz_aware=True)
    return client[os.getenv("DB_NAME", "fitpulse")]


db = get_db()

# See-through tints, so the same styles work in light and dark mode
st.markdown("""<style>
.block-container {max-width: 880px; padding-top: 3rem;}
.card {border: 1px solid rgba(136,158,255,.45); border-radius: 14px;
       padding: .85rem 1.1rem; margin-bottom: .6rem;}
.row {display: flex; justify-content: space-between; align-items: center;
      gap: 1rem; flex-wrap: wrap;}
.title {font-weight: 600;}
.muted {opacity: .65; font-size: .85rem;}
.chip {display: inline-block; border-radius: 99px; padding: .15rem .7rem;
       margin: .5rem .35rem 0 0; font-size: .82rem;
       background: rgba(136,158,255,.18);}
.chip.coral {background: rgba(255,140,139,.22);}
.dot {display: inline-block; width: .55rem; height: .55rem;
      border-radius: 50%; margin-right: .55rem; background: #889EFF;}
.dot.workout {background: #FF8C8B;}
.dot.meal {background: #BCC6D7;}
</style>""", unsafe_allow_html=True)

TITLES = {"workout": "Workout", "meal": "Meal",
          "body_metric": "Body check-in"}
FIELDS = {"durationMin": "{} min", "calories": "{} kcal burned",
          "caloriesIn": "{} kcal eaten", "gps.distanceKm": "{} km",
          "weightKg": "{} kg", "city": "{}", "device": "Tracked with {}",
          "laps": "{} laps", "poolLengthM": "{} m pool"}
LABELS = {"userId": "Person", "durationMin": "Minutes",
          "calories": "Calories", "gps.distanceKm": "Distance (km)",
          "device": "Device", "photos": "Photos", "laps": "Laps"}


def friendly_day(day):
    gap = (datetime.now(timezone.utc).date() - day).days
    return {0: "Today", 1: "Yesterday"}.get(gap, f"{day:%a %d %b}")


def activity_card(doc):
    """One card per activity. Unknown new fields still show up."""
    kind = doc.get("type", "activity")
    chips = ""
    flat = pd.json_normalize(
        {k: v for k, v in doc.items()
         if k not in ("type", "startedAt", "source")}).to_dict("records")
    for key, value in (flat[0] if flat else {}).items():
        if key == "photos":
            text = f"{len(value)} photo" + ("s" if len(value) != 1 else "")
        else:
            text = FIELDS.get(key, key + ": {}").format(value)
        tone = " coral" if key == "calories" else ""
        chips += f'<span class="chip{tone}">{escape(text)}</span>'
    when = doc["startedAt"]
    title = TITLES.get(kind, kind.replace("_", " ").title())
    return (f'<div class="card"><div class="row">'
            f'<span class="title"><span class="dot {escape(kind)}"></span>'
            f'{escape(title)}</span><span class="muted">'
            f'{friendly_day(when.date())}, {when:%H:%M} UTC</span></div>'
            f'{chips}</div>')


def to_table(docs):
    """Documents -> table. A missing field becomes an empty cell."""
    def show(v):
        if isinstance(v, list):
            return ", ".join(map(str, v))
        if pd.isna(v):
            return ""
        if isinstance(v, float) and v.is_integer():
            return str(int(v))
        return str(v)

    df = pd.json_normalize(docs)
    for col in df.columns:
        df[col] = df[col].map(show)
    return df.rename(columns=LABELS)


users = {u["_id"]: u for u in db.users.find()}
if not users:
    st.title("FitPulse")
    st.info("Nothing here yet. Run generate.py, then refresh.")
    st.stop()


def name_of(user_id):
    return users[user_id].get("name", user_id)


st.sidebar.markdown("### FitPulse")
uid = st.sidebar.selectbox("Who are we looking at?", sorted(users),
                           format_func=name_of)
st.sidebar.button("Refresh data", width="stretch")

me = users[uid]
st.title(f"{name_of(uid)}'s activity")
if me.get("goal"):
    st.markdown(f"Working towards: **{me['goal']}**")

timeline_tab, calories_tab, streak_tab, schema_tab = st.tabs(
    ["Timeline", "Calories", "Streaks", "Data variety"])

# ---- Q2: last 20 activities
with timeline_tab:
    st.subheader("Last 20 activities")
    rows = list(db.activities.find({"userId": uid}, {"_id": 0, "userId": 0})
                .sort("startedAt", -1).limit(20))
    if rows:
        with st.container(height=520, border=False):
            st.markdown("".join(map(activity_card, rows)),
                        unsafe_allow_html=True)
    else:
        st.info("No activities yet. The first one will show up here.")

# ---- Q5: daily calorie burn
with calories_tab:
    st.subheader("Calories burned each day")
    report = list(db.daily_calories.find({"_id.userId": uid})
                  .sort("_id.day", 1))
    if report:
        chart = pd.DataFrame({
            "day": [r["_id"]["day"].strftime("%d %b") for r in report],
            "calories": [r["calories"] for r in report]})
        a, b, c = st.columns(3)
        a.metric("Latest day", f"{chart.calories.iloc[-1]:,} kcal",
                 border=True)
        b.metric("Daily average", f"{chart.calories.mean():,.0f} kcal",
                 border=True)
        c.metric("Best day", f"{chart.calories.max():,} kcal", border=True)
        bars = alt.Chart(chart).mark_bar(
            color="#FF8C8B", cornerRadiusTopLeft=4, cornerRadiusTopRight=4
        ).encode(
            x=alt.X("day:N", sort=None, title=None,
                    axis=alt.Axis(labelAngle=-45, labelOverlap=True)),
            y=alt.Y("calories:Q", title="kcal"),
            tooltip=["day", "calories"])
        st.altair_chart(bars, width="stretch")
        st.caption("Only days with a logged workout are shown. "
                   "Days are in UTC.")
    else:
        st.info("No report for this person yet.")

# ---- Q6: streak leaderboard
with streak_tab:
    st.subheader("Who's on a roll")
    yesterday = datetime.now(timezone.utc).date() - timedelta(days=1)
    board = []
    for user_id, u in users.items():
        s = u.get("streak") or {}
        alive = "lastDay" in s and s["lastDay"].date() >= yesterday
        board.append((s.get("count", 0) if alive else 0, name_of(user_id)))
    board.sort(key=lambda x: (-x[0], x[1]))
    html, rank, previous = "", 0, None
    for position, (days, name) in enumerate(board, 1):
        if days != previous:
            rank, previous = position, days
        text = f"{days} day{'s' if days != 1 else ''}" if days \
            else "Ready for a fresh start"
        tone = " coral" if days and rank == 1 else ""
        html += (f'<div class="card row"><span class="title">'
                 f'<span class="muted">{rank}&emsp;</span>{escape(name)}'
                 f'</span><span class="chip{tone}" style="margin:0">'
                 f'{text}</span></div>')
    st.markdown(html, unsafe_allow_html=True)

# ---- Schema variety
with schema_tab:
    st.subheader("Every workout is a little different")
    workouts = {"type": "workout"}
    total = db.activities.count_documents(workouts)
    cols = st.columns(3)
    for col, (label, field) in zip(cols, [("With GPS", "gps"),
                                          ("With photos", "photos"),
                                          ("With calories", "calories")]):
        n = db.activities.count_documents(
            {**workouts, field: {"$exists": True}})
        col.metric(label, f"{n} of {total}", border=True)

    fields = {"_id": 0, "userId": 1, "durationMin": 1, "calories": 1,
              "gps": 1, "photos": 1, "device": 1, "laps": 1}
    # a few of each kind, so the differences are always visible
    sample = []
    for condition in [{"gps": {"$exists": True}},
                      {"photos": {"$exists": True}},
                      {"gps": {"$exists": False},
                       "photos": {"$exists": False}}]:
        sample += list(db.activities.find({**workouts, **condition}, fields)
                       .sort("startedAt", -1).limit(5))
    if sample:
        df = to_table(sample)
        df["Person"] = df["Person"].map(name_of)
        st.dataframe(df, hide_index=True)
        st.caption("Same collection, no fixed columns. An empty cell means that workout does not have the field.")