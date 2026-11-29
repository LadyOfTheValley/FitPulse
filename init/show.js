const fp = db.getSiblingDB("fitpulse")
print("--- How activities are spread over the shards")
print(fp.activities.getShardDistribution())
const stage = q => q.explain().queryPlanner.winningPlan.stage
print("--- Q2, one user:", stage(fp.activities.find({userId: "u01"})
      .sort({startedAt: -1}).limit(20)))
print("--- All users:   ", stage(fp.activities.find({type: "workout"})))
