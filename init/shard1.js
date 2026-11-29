rs.initiate({_id: "shard1", members: [
  {_id: 0, host: "s1a:27017"},
  {_id: 1, host: "s1b:27017"},
  {_id: 2, host: "s1c:27017"}]})
