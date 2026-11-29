import os
import random
from datetime import datetime, timedelta, timezone

from dotenv import load_dotenv
from pymongo import MongoClient
from analytics import build_report

load_dotenv()
client = MongoClient(os.environ["MONGODB_URI"], tz_aware=True,
                     w="majority", retryWrites=True)
db = client[os.getenv("DB_NAME", "fitpulse")]

random.seed(42)  # same data shape on every run
NOW = datetime.now(timezone.utc).replace(microsecond=0)
TODAY = NOW.replace(hour=0, minute=0, second=0)  # midnight UTC

NAMES = ["Asmaa", "Yacine", "Sara", "Karim", "Lina",
         "Hiba", "Ines", "Walid", "Meriem", "Sofiane"]
CITIES = ["Setif", "Algiers", "Oran", "Constantine", "Annaba"]
USERS = [f"u{i:02d}" for i in range(1, 11)]
HOME = {uid: CITIES[i % len(CITIES)] for i, uid in enumerate(USERS)}

failures = []


def check(label, ok):
    print(f"  [{'PASS' if ok else 'FAIL'}] {label}")
    if not ok:
        failures.append(label)


def ensure_index(coll, keys):
    existing = [list(i["key"]) for i in coll.index_information().values()]
    if keys not in existing:
        coll.create_index(keys)


# ---------------------------------------------------------------- setup
def reset():
    # delete_many (not drop) keeps indexes and sharding in place
    for name in ["users", "activities", "activity_streams", "daily_calories"]:
        db[name].delete_many({})
    ensure_index(db.activities, [("userId", 1), ("startedAt", -1)])
    ensure_index(db.activity_streams, [("userId", 1)])
    ensure_index(db.daily_calories, [("_id.day", 1)])


def seed_users():
    db.users.insert_many([{
        "_id": uid,
        "name": name,
        "goal": random.choice(["lose weight", "run 10k", "build muscle"]),
        "weightKg": round(random.uniform(55, 95), 1),
        "contact": {"email": f"{name.lower()}@example.com"},
    } for uid, name in zip(USERS, NAMES)])


def at(days_ago, hour):
    return TODAY - timedelta(days=days_ago) + timedelta(hours=hour)


def workout(uid, when, city=None):
    """A workout with randomly varied fields."""
    doc = {"userId": uid, "type": "workout", "startedAt": when,
           "city": city or HOME[uid], "durationMin": random.randint(20, 75)}
    if random.random() < 0.85:
        doc["calories"] = random.randint(120, 700)
    if random.random() < 0.40:
        doc["gps"] = {"distanceKm": round(random.uniform(2, 12), 1)}
    if random.random() < 0.15:
        doc["photos"] = [f"img/{uid}_{random.randint(1, 999)}.jpg"]
    if random.random() < 0.30:
        doc["device"] = random.choice(["watch", "chest strap", "phone"])
    return doc


def trains_on(uid, days_ago):
    """Fixed patterns so that streak results are predictable."""
    if uid == "u01":
        return True                      # every day
    if uid == "u02":
        return days_ago <= 4             # days 1-4, rest on day 5
    if uid in ("u03", "u04") and days_ago <= 3:
        return False                     # stopped 3 days ago
    return random.random() < 0.6


def seed_history():
    """30 days of history (days 1..29 before today)."""
    docs = []
    for uid in USERS:
        for d in range(29, 0, -1):
            if trains_on(uid, d):
                docs.append(workout(uid, at(d, random.randint(6, 20))))
            docs.append({"userId": uid, "type": "meal",
                         "startedAt": at(d, 13),
                         "caloriesIn": random.randint(300, 900)})
            if d % 7 == 0:
                docs.append({"userId": uid, "type": "body_metric",
                             "startedAt": at(d, 7),
                             "weightKg": round(random.uniform(55, 95), 1)})
    # Two cities within 24h, on purpose, for u02 and u05 only
    docs.append(workout("u02", at(1, 21), city="Oran"))
    docs.append(workout("u05", at(10, 8)))
    docs.append(workout("u05", at(10, 11), city="Algiers"))
    db.activities.insert_many(docs)


# ---------------------------------------------------------------- Q1
def q1_insert():
    def t(minutes_ago):  # always today, never in the future
        return max(NOW - timedelta(minutes=minutes_ago), TODAY)

    def w(uid, minutes_ago, **extra):
        return {"userId": uid, "type": "workout",
                "startedAt": t(minutes_ago), "source": "q1", **extra}

    logs = [
        w("u01", 90, city=HOME["u01"], durationMin=35, calories=320,
          gps={"distanceKm": 5.2}),                          # GPS
        w("u01", 80, durationMin=20),                        # duration only
        w("u01", 70, calories=210, photos=["img/a.jpg"]),    # photos
        w("u01", 60, durationMin=50, calories=450, device="chest strap"),
        w("u02", 55, durationMin=45),
        w("u02", 50, city=HOME["u02"], calories=500,
          gps={"distanceKm": 8.0}),
        w("u02", 45, durationMin=30, photos=["img/b.jpg", "img/c.jpg"]),
        w("u03", 40, durationMin=25, calories=180),
        w("u03", 35, durationMin=60, laps=40, poolLengthM=25),  # new device
        w("u03", 30, calories=260, photos=["img/d.jpg"]),
    ]
    ids = db.activities.insert_many(logs).inserted_ids

    # Heavy sensor data lives in its own collection, with the same _id
    db.activity_streams.insert_one({
        "_id": ids[0], "userId": "u01",
        "heartRate": [random.randint(100, 170) for _ in range(600)]})

    print("\nQ1: insert 10 varied workout logs for 3 users")
    mine = list(db.activities.find({"source": "q1"}))
    check("10 logs inserted", len(mine) == 10)
    check("3 users", {d["userId"] for d in mine} == {"u01", "u02", "u03"})
    check("at least 4 different field combinations",
          len({tuple(sorted(d)) for d in mine}) >= 4)


# ---------------------------------------------------------------- Q2
def q2_timeline(uid="u01"):
    query = lambda: db.activities.find({"userId": uid}) \
        .sort("startedAt", -1).limit(20)
    rows = list(query())
    plan = query().explain()
    stats = plan["executionStats"]

    print(f"\nQ2: last 20 activities of {uid}")
    for r in rows[:5]:
        extra = sorted(set(r) - {"_id", "userId", "type", "startedAt"})
        print(f"     {r['startedAt']:%d %b %H:%M}  {r['type']:<12} {extra}")
    print(f"     server time {stats['executionTimeMillis']} ms, "
          f"documents examined {stats['totalDocsExamined']}")
    times = [r["startedAt"] for r in rows]
    check("20 rows returned", len(rows) == 20)
    check("newest first", times == sorted(times, reverse=True))
    check("index used", "IXSCAN" in str(plan["queryPlanner"]))
    check("under 100 ms", stats["executionTimeMillis"] < 100)


# ---------------------------------------------------------------- Q3
def q3_update_profile(uid="u01"):
    before = db.users.find_one({"_id": uid})
    result = db.users.update_one({"_id": uid}, {"$set": {
        "goal": "run a half marathon",
        "weightKg": 63.5,
        "contact.phone": "+213 000 00 00 00"}})
    after = db.users.find_one({"_id": uid})

    print(f"\nQ3: update the profile of {uid}")
    check("one profile matched", result.matched_count == 1)
    check("new values saved", after["weightKg"] == 63.5
          and after["goal"] == "run a half marathon"
          and "phone" in after["contact"])
    check("email left untouched",
          after["contact"]["email"] == before["contact"]["email"])


# ---------------------------------------------------------------- Q4
def q4_two_cities():
    pipeline = [
        {"$match": {"type": "workout", "city": {"$exists": True}}},
        {"$setWindowFields": {
            "partitionBy": "$userId", "sortBy": {"startedAt": 1},
            "output": {
                "prevCity": {"$shift": {"output": "$city", "by": -1}},
                "prevAt": {"$shift": {"output": "$startedAt", "by": -1}}}}},
        {"$match": {"prevAt": {"$ne": None}, "$expr": {"$and": [
            {"$ne": ["$city", "$prevCity"]},
            {"$lte": [{"$subtract": ["$startedAt", "$prevAt"]},
                      86400000]}]}}},
        {"$group": {"_id": "$userId"}},
        {"$sort": {"_id": 1}},
    ]
    found = [d["_id"] for d in db.activities.aggregate(pipeline)]

    print("\nQ4: users with two cities within 24h")
    print("    ", found)
    check("exactly u02 and u05", found == ["u02", "u05"])


# ---------------------------------------------------------------- Q5
def q5_daily_report():
    build_report(db)
    report_total = sum(r["calories"] for r in db.daily_calories.find())
    raw_total = sum(w.get("calories", 0)
                    for w in db.activities.find({"type": "workout"}))

    print("\nQ5: daily calorie-burn report")
    for r in db.daily_calories.find({"_id.userId": "u01"}) \
            .sort("_id.day", -1).limit(3):
        print(f"     u01  {r['_id']['day']:%d %b}  {r['calories']} kcal "
              f"({r['workouts']} workouts)")
    check("report is not empty", db.daily_calories.count_documents({}) > 0)
    check("report total equals raw total", report_total == raw_total)


# ---------------------------------------------------------------- Q6
def update_streak(uid, when):
    """Call after each new workout. Workouts must arrive in date order."""
    today = when.replace(hour=0, minute=0, second=0, microsecond=0)
    yesterday = today - timedelta(days=1)
    db.users.update_one(
        {"_id": uid, "streak.lastDay": {"$not": {"$gte": today}}},
        [{"$set": {"streak": {
            "count": {"$cond": [{"$eq": ["$streak.lastDay", yesterday]},
                                {"$add": ["$streak.count", 1]}, 1]},
            "lastDay": today}}}])


def current_streak(user):
    s = user.get("streak")
    if not s or s["lastDay"] < TODAY - timedelta(days=1):
        return 0
    return s["count"]


def q6_streaks():
    print("\nQ6: activity streaks (takes a moment)")
    db.users.update_many({}, {"$unset": {"streak": ""}})
    for w in db.activities.find({"type": "workout"}).sort("startedAt", 1):
        update_streak(w["userId"], w["startedAt"])

    board = {u["_id"]: current_streak(u) for u in db.users.find()}
    for uid, n in sorted(board.items(), key=lambda x: -x[1]):
        print(f"     {uid}  {n}")
    check("u01 streak is 30", board["u01"] == 30)
    check("u02 streak is 5", board["u02"] == 5)
    check("u03 restarted at 1", board["u03"] == 1)
    check("u04 lost the streak (0)", board["u04"] == 0)

    update_streak("u01", NOW)  # a second workout the same day
    check("same day does not count twice",
          current_streak(db.users.find_one({"_id": "u01"})) == 30)


if __name__ == "__main__":
    client.admin.command("ping")
    print("Connected. Generating data...")
    reset()
    seed_users()
    seed_history()
    q1_insert()
    q2_timeline()
    q3_update_profile()
    q4_two_cities()
    q5_daily_report()
    q6_streaks()
    print("\n" + (f"{len(failures)} check(s) FAILED: {failures}"
                  if failures else "ALL CHECKS PASSED"))