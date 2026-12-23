# finds services, their language and test shards; writes the matrix for the next job
require "json"
require "digest"
rows = Dir.glob("svc/*/ci.json").sort.flat_map do |f|
  c = JSON.parse(File.read(f))
  dir = File.dirname(f)
  (c["shards"] || [1]).map do |s|
    { "dir" => dir, "lang" => c["lang"], "shard" => s, "experimental" => c.fetch("experimental", false),
      "env" => c["env"] || {}, "digest" => Digest::SHA256.hexdigest(Dir.glob("#{dir}/**/*").select { |x| File.file?(x) }.sort.map { |x| File.read(x) }.join)[0, 8] }
  end
end
File.open(ENV.fetch("GITHUB_OUTPUT"), "a") do |o|
  o.puts "matrix=#{JSON.generate("include" => rows)}"
  o.puts "langs=#{JSON.generate(rows.map { |r| r["lang"] }.uniq)}"
  o.puts "count=#{rows.size}"
end
puts JSON.pretty_generate(rows)
