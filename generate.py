
from datetime import datetime, timezone
from db import users, activities

# ---------------------------------
# 1. Three users
# ---------------------------------

user_docs = [
    {
        "_id": "U001",
        "name": "Amine",
        "goal": "weight_loss",
        "weightKg": 82,
        "contact": "amine@example.com",
        "streak": {"count": 5, "lastDay": "2026-11-27"}
    },
    {
        "_id": "U002",
        "name": "Sara",
        "goal": "muscle_gain",
        "weightKg": 56,
        "contact": "sara@example.com",
        "streak": {"count": 12, "lastDay": "2026-11-27"}
    },
    {
        "_id": "U003",
        "name": "Yacine",
        "goal": "general_fitness",
        "weightKg": 74,
        "contact": "yacine@example.com",
        "streak": {"count": 3, "lastDay": "2026-11-27"}
    }
]

# ---------------------------------
# 2. Ten workout-log entries
# ---------------------------------

activity_docs = [

    # A001: Workout with GPS
    {
        "_id": "A001",
        "userId": "U001",
        "type": "workout",
        "startedAt": datetime(2026, 11, 27, 8, 0, tzinfo=timezone.utc),
        "durationMin": 45,
        "calories": 320,
        "city": "Constantine",
        "gps": {
            "latitude": 36.365,
            "longitude": 6.614
        }
    },

    # A002: Only duration (besides mandatory fields)
    {
        "_id": "A002",
        "userId": "U002",
        "type": "workout",
        "startedAt": datetime(2026, 11, 27, 9, 0, tzinfo=timezone.utc),
        "durationMin": 30
    },

    # A003: Workout with photos
    {
        "_id": "A003",
        "userId": "U003",
        "type": "workout",
        "startedAt": datetime(2026, 11, 27, 10, 0, tzinfo=timezone.utc),
        "durationMin": 60,
        "calories": 450,
        "photos": ["workout1.jpg", "workout2.jpg"]
    },

    # A004: Basic workout with calories
    {
        "_id": "A004",
        "userId": "U001",
        "type": "workout",
        "startedAt": datetime(2026, 11, 26, 7, 30, tzinfo=timezone.utc),
        "calories": 250
    },

    # A005: Workout with duration, calories and city
    {
        "_id": "A005",
        "userId": "U002",
        "type": "workout",
        "startedAt": datetime(2026, 11, 26, 8, 0, tzinfo=timezone.utc),
        "durationMin": 50,
        "calories": 380,
        "city": "Algiers"
    },

    # A006: Workout with GPS and calories
    {
        "_id": "A006",
        "userId": "U003",
        "type": "workout",
        "startedAt": datetime(2026, 11, 25, 16, 0, tzinfo=timezone.utc),
        "calories": 290,
        "gps": {
            "latitude": 36.75,
            "longitude": 3.06
        }
    },

    # A007: Workout with photos and duration
    {
        "_id": "A007",
        "userId": "U001",
        "type": "workout",
        "startedAt": datetime(2026, 11, 25, 9, 0, tzinfo=timezone.utc),
        "durationMin": 40,
        "photos": ["running.jpg"]
    },

    # A008: Workout with city and calories
    {
        "_id": "A008",
        "userId": "U002",
        "type": "workout",
        "startedAt": datetime(2026, 11, 24, 17, 0, tzinfo=timezone.utc),
        "calories": 400,
        "city": "Constantine"
    },

    # A009: Workout with duration and GPS
    {
        "_id": "A009",
        "userId": "U003",
        "type": "workout",
        "startedAt": datetime(2026, 11, 24, 7, 0, tzinfo=timezone.utc),
        "durationMin": 35,
        "gps": {
            "latitude": 36.365,
            "longitude": 6.614
        }
    },

    # A010: Workout with multiple optional fields
    {
        "_id": "A010",
        "userId": "U001",
        "type": "workout",
        "startedAt": datetime(2026, 11, 23, 8, 30, tzinfo=timezone.utc),
        "durationMin": 55,
        "calories": 420,
        "city": "Algiers",
        "photos": ["gym_session.jpg"]
    }
]

# ---------------------------------
# 3. Insert or update documents
# ---------------------------------

for user in user_docs:
    users.replace_one(
        {"_id": user["_id"]},
        user,
        upsert=True
    )

for activity in activity_docs:
    activities.replace_one(
        {"_id": activity["_id"]},
        activity,
        upsert=True
    )

print("Successfully inserted/updated 3 users.")
print("Successfully inserted/updated 10 workout logs.")

print("Total users:", users.count_documents({}))
print("Total workout logs:",
      activities.count_documents({"type": "workout"}))
