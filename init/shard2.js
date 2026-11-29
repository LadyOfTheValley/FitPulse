rs.initiate({_id: "shard2", members: [
  {_id: 0, host: "s2a:27017"},
  {_id: 1, host: "s2b:27017"},
  {_id: 2, host: "s2c:27017"}]})
