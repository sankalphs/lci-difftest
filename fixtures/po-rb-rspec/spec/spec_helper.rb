# frozen_string_literal: true

if ENV["COVER"] == "1"
  require "coverage"
  Coverage.start(lines: true)
end
$LOAD_PATH.unshift File.expand_path("../lib", __dir__)
require "ledger"

RSpec.configure do |c|
  c.example_status_persistence_file_path = ENV["RSPEC_STATUS"] || "tmp/examples.txt"
  c.failure_exit_code = Integer(ENV.fetch("FAIL_CODE", "1"))
  c.filter_run_excluding slow: true unless ENV["SLOW"]
  if ENV["COVER"] == "1"
    c.after(:suite) do
      root = "#{Dir.pwd}/lib/"
      rows = Coverage.result.select { |f, _| f.start_with?(root) }.map do |f, r|
        l = r[:lines].compact
        [f.delete_prefix(root), l.count(&:positive?), l.size]
      end
      File.write("coverage.txt", rows.sort.map { |r| r.join(" ") }.join("\n") + "\n")
    end
  end
end
