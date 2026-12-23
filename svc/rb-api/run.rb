require "json"
abort "no shard" unless ENV["SHARD"]
puts "DIFF::rb.shard#{ENV["SHARD"]}.mode=#{ENV["MODE"].inspect}"
puts "DIFF::rb.shard#{ENV["SHARD"]}.cwd=#{Dir.pwd.sub(ENV["GITHUB_WORKSPACE"], "WS")}"
File.write("result.json", JSON.generate(shard: ENV["SHARD"].to_i, ok: ENV["SHARD"] != "2"))
# planted: shard 2 ends through exit! after a flush, so at_exit does not run
if ENV["SHARD"] == "2"
  $stdout.flush
  exit!(12)
end
