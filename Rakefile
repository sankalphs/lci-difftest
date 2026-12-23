# frozen_string_literal: true

require "rake/testtask"

Rake::TestTask.new(:test) do |t|
  t.libs << "test" << "lib"
  t.test_files = FileList["test/**/*_test.rb"].exclude("test/env_test.rb")
  t.warning = ENV["RUBY_W"] == "1"
end

Rake::TestTask.new(:env) do |t|
  t.libs << "test" << "lib"
  t.test_files = FileList["test/env_test.rb"]
end

desc "syntax check"
task :syntax do
  sh "ruby", "-wc", *FileList["lib/**/*.rb"]
end

desc "fails in a child with its own code"
task :child do
  sh "ruby -e 'exit 42'"
end

task :abort do
  abort "rake aborts"
end

task default: %i[syntax test]
