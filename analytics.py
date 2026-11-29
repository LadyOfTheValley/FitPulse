"""Analytics job: rebuild the daily per-user calorie report (Q5).

Run on its own:   python analytics.py
Also imported by generate.py.
"""
import os

from dotenv import load_dotenv
from pymongo import MongoClient


def build_report(db):
    db.activities.aggregate([
        {"$match": {"type": "workout"}},
        {"$group": {
            "_id": {"userId": "$userId", "day": {"$dateTrunc": {
                "date": "$startedAt", "unit": "day"}}},
            "calories": {"$sum": "$calories"},
            "workouts": {"$sum": 1}}},
        {"$merge": {"into": "daily_calories", "whenMatched": "replace"}},
    ])


if __name__ == "__main__":
    load_dotenv()
    client = MongoClient(os.environ["MONGO_URI"], w="majority")
    database = client[os.getenv("DB_NAME", "fitpulse")]
    build_report(database)
    print("Report rows:", database.daily_calories.count_documents({}))