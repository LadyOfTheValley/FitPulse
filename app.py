import os
from datetime import datetime, timedelta, timezone

import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv()
db = MongoClient(os.environ["MONGODB_URI"]).fitpulse

st.title("FitPulse Dashboard")
st.button("Refresh")

user_ids = db.users.distinct("_id")
if not user_ids:
    st.warning("No users yet. Run your data generator first.")
    st.stop()
uid = st.selectbox("User", user_ids)

# 1. Timeline (Q2)
st.header("Last 20 activities")
rows = list(db.activities.find({"userId": uid}, {"_id": 0})
            .sort("startedAt", -1).limit(20))
st.dataframe(pd.json_normalize(rows))

# 2. Daily calories (Q5)
st.header("Daily calories burned")
report = list(db.daily_calories.find({"_id.userId": uid}).sort("_id.day", 1))
if report:
    chart = pd.DataFrame({
        "day": [r["_id"]["day"].date().isoformat() for r in report],
        "calories": [r["calories"] for r in report],
    })
    st.bar_chart(chart, x="day", y="calories")
else:
    st.info("No report yet. Run analytics.py.")

# 3. Streak leaderboard (Q6)
st.header("Streak leaderboard")
yesterday = (datetime.now(timezone.utc) - timedelta(days=1)).date()
board = []
for u in db.users.find({}, {"name": 1, "streak": 1}):
    s = u.get("streak", {})
    last = s.get("lastDay")
    active = last is not None and last.date() >= yesterday
    board.append({"user": u.get("name", u["_id"]),
                  "streak": s.get("count", 0) if active else 0})
st.dataframe(pd.DataFrame(board).sort_values("streak", ascending=False),
             hide_index=True)

# 4. Schema variety
st.header("Schema variety")
sample = list(db.activities.find({"type": "workout"}, {"_id": 0}).limit(15))
st.dataframe(pd.json_normalize(sample))
st.caption("Empty cells are fields that a document does not have.")