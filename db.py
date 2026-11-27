
import os
from dotenv import load_dotenv
from pymongo import MongoClient, DESCENDING, ASCENDING

# Load environment variables
load_dotenv()

MONGODB_URI = os.getenv("MONGODB_URI")
DATABASE_NAME = os.getenv("DATABASE_NAME", "FitPulse")

if not MONGODB_URI:
    raise ValueError("MONGODB_URI is missing from .env")

# MongoDB connection
client = MongoClient(
    MONGODB_URI,
    serverSelectionTimeoutMS=10000
)

# Verify connection
client.admin.command("ping")

# Select database
db = client[DATABASE_NAME]

# Collections
users = db["users"]
activities = db["activities"]
activity_streams = db["activity_streams"]
daily_calories = db["daily_calories"]


def create_indexes():

    # users: _id index is automatic

    # activities: retrieve a user's activities
    # ordered by most recent first
    activities.create_index([
        ("userId", ASCENDING),
        ("startedAt", DESCENDING)
    ])

    # activity_streams: retrieve streams by user
    activity_streams.create_index([
        ("userId", ASCENDING)
    ])

    # daily_calories: _id index is automatic
    # The compound _id contains userId and day


# Create indexes when the module is initialized
create_indexes()


if __name__ == "__main__":
    print("Connected to MongoDB:", db.name)
    print("Collections:", db.list_collection_names())
    print("Indexes created successfully.")
    client.close()
