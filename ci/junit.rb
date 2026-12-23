# frozen_string_literal: true

# RSpec formatter: JUnit file, annotations on stderr, outputs.
class CiJunit
  RSpec::Core::Formatters.register self, :example_failed, :dump_summary, :stop

  def initialize(output)
    @output = output
  end

  def example_failed(n)
    loc = n.example.location.sub("./", "")
    file, line = loc.split(":")
    warn "::error file=#{file},line=#{line},title=rspec::#{n.exception.message.strip.gsub("%", "%25").gsub("\n", "%0A")}"
  end

  def stop(n)
    @rows = n.examples.map { |e| [e.full_description, e.execution_result.status] }.sort
  end

  def dump_summary(s)
    @output.puts "<testsuite tests=\"#{s.example_count}\" failures=\"#{s.failure_count}\" pending=\"#{s.pending_count}\">"
    @rows.each { |d, st| @output.puts "<testcase name=\"#{d}\" status=\"#{st}\"/>" }
    @output.puts "</testsuite>"
    return unless ENV["GITHUB_OUTPUT"]

    File.write(ENV["GITHUB_OUTPUT"], "failures=#{s.failure_count}\nexamples=#{s.example_count}\n", mode: "a")
  end
end
