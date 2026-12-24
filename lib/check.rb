# the greeting must name the city
abort "no city" unless File.read("lib/hello.txt").match?(/Zürich/)
puts "ok"
