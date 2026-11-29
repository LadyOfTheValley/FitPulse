"""Write continuously for 90 seconds while you kill a database node."""
import os
import time
import uuid
from datetime import datetime, timezone

from pymongo import MongoClient
from pymongo.errors import PyMongoError

client = MongoClient(os.getenv("CLUSTER_URI", "mongodb://localhost:27030/"),
                     w="majority", retryWrites=True,
                     serverSelectionTimeoutMS=30000, timeoutMS=30000)
coll = client.fitpulse.activities
run = uuid.uuid4().hex

ok = failed = i = 0
longest = 0.0
start = last_print = time.time()
print("Writing for 90 s. Kill a primary now, from another terminal.")
while time.time() - start < 90:
    before = time.time()
    try:
        coll.insert_one({"userId": f"u{i % 10 + 1:02d}",
                         "type": "failover_test", "run": run,
                         "startedAt": datetime.now(timezone.utc)})
        ok += 1
    except PyMongoError as e:
        failed += 1
        print("  write failed:", type(e).__name__)
    waited = time.time() - before
    longest = max(longest, waited)
    if waited > 2:
        print(f"  a write waited {waited:.1f} s")
    if time.time() - last_print >= 5:
        print(f"{datetime.now():%H:%M:%S}  ok={ok}  failed={failed}")
        last_print = time.time()
    i += 1
    time.sleep(0.1)

stored = coll.count_documents({"run": run})
print(f"\nConfirmed writes: {ok}   found in database: {stored}")
print(f"Failed writes: {failed}   longest wait: {longest:.1f} s")
coll.delete_many({"type": "failover_test"})
print("Test documents removed.")
