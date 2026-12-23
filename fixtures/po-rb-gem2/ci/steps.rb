# prints the outcome of every step of the job (toJSON(steps) on the env)
require "json"
JSON.parse(ENV.fetch("STEPS")).each { |k, v| puts "DIFF::#{ENV["P"]}.#{k}=#{v["outcome"]}/#{v["conclusion"]}" }
