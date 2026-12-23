require "./ledger"
case ARGV[0]?
when "add"  then puts Ledger.add(ARGV[1].to_i, ARGV[2].to_i)
when "day"  then puts "DIFF::day=#{Ledger.day(ARGV[1].to_i64)}"
when "home" then puts ENV["HOME"]
else
  STDERR.puts "usage"
  exit 2
end
