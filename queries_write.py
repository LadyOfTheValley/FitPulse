
from datetime import datetime, timezone
from db import users, activities


def insert_q1_workout_logs():
    # Ensure the three users exist before inserting their workouts.
    user_ids = ["U001", "U002", "U003"]

    existing_users = users.count_documents({
        "_id": {"$in": user_ids}
    })

    if existing_users != 3:
        raise ValueError(
            "The three users must be inserted first. Run generate.py."
        )

    workout_logs = [
        {
            "_id": "A001",
            "userId": "U001",
            "type": "workout",
            "startedAt": datetime(2026, 11, 27, 8, 0, tzinfo=timezone.utc),
            "durationMin": 45,
            "calories": 320,
            "city": "Constantine",
            "gps": {"latitude": 36.365, "longitude": 6.614}
        },
        {
            "_id": "A002",
            "userId": "U002",
            "type": "workout",
            "startedAt": datetime(2026, 11, 27, 9, 0, tzinfo=timezone.utc),
            "durationMin": 30
        },
        {
            "_id": "A003",
            "userId": "U003",
            "type": "workout",
            "startedAt": datetime(2026, 11, 27, 10, 0, tzinfo=timezone.utc),
            "durationMin": 60,
            "calories": 450,
            "photos": ["workout1.jpg", "workout2.jpg"]
        },
        {
            "_id": "A004",
            "userId": "U001",
            "type": "workout",
            "startedAt": datetime(2026, 11, 26, 7, 30, tzinfo=timezone.utc),
            "calories": 250
        },
        {
            "_id": "A005",
            "userId": "U002",
            "type": "workout",
            "startedAt": datetime(2026, 11, 26, 8, 0, tzinfo=timezone.utc),
            "durationMin": 50,
            "calories": 380,
            "city": "Algiers"
        },
        {
            "_id": "A006",
            "userId": "U003",
            "type": "workout",
            "startedAt": datetime(2026, 11, 25, 16, 0, tzinfo=timezone.utc),
            "calories": 290,
            "gps": {"latitude": 36.75, "longitude": 3.06}
        },
        {
            "_id": "A007",
            "userId": "U001",
            "type": "workout",
            "startedAt": datetime(2026, 11, 25, 9, 0, tzinfo=timezone.utc),
            "durationMin": 40,
            "photos": ["running.jpg"]
        },
        {
            "_id": "A008",
            "userId": "U002",
            "type": "workout",
            "startedAt": datetime(2026, 11, 24, 17, 0, tzinfo=timezone.utc),
            "calories": 400,
            "city": "Constantine"
        },
        {
            "_id": "A009",
            "userId": "U003",
            "type": "workout",
            "startedAt": datetime(2026, 11, 24, 7, 0, tzinfo=timezone.utc),
            "durationMin": 35,
            "gps": {"latitude": 36.365, "longitude": 6.614}
        },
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

    # Avoid duplicate-key errors if Q1 is executed again.
    for log in workout_logs:
        activities.replace_one(
            {"_id": log["_id"]},
            log,
            upsert=True
        )

    print("Q1 completed successfully.")
    print("Workout logs inserted:", len(workout_logs))
    print("Total workout logs:", activities.count_documents(
        {"type": "workout"}
    ))


if __name__ == "__main__":
    insert_q1_workout_logs()
