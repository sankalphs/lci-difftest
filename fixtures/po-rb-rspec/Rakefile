# frozen_string_literal: true

require "rspec/core/rake_task"

RSpec::Core::RakeTask.new(:spec) { |t| t.verbose = false }
RSpec::Core::RakeTask.new(:soft) do |t|
  t.verbose = false
  t.fail_on_error = false
end
task default: :spec
