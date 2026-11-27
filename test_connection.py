
import os
from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv()

MONGODB_URI = os.getenv("MONGODB_URI")
DATABASE_NAME = os.getenv("DATABASE_NAME")

if not MONGODB_URI:
    raise ValueError("MONGODB_URI not found in .env")

client = MongoClient(MONGODB_URI, serverSelectionTimeoutMS=10000)

try:
    client.admin.command("ping")
    print("Successfully connected to MongoDB Atlas!")

    db = client[DATABASE_NAME]
    print("Database:", db.name)

except Exception as e:
    print("Connection failed:", e)

finally:
    client.close()
