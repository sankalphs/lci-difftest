# frozen_string_literal: true

$LOAD_PATH.unshift File.expand_path("../lib", __dir__)
require "textstat"
require "minitest/autorun"

# A small JUnit writer plus step summary and outputs, as a CI reporter gem does.
class CiReporter < Minitest::StatisticsReporter
  def record(r)
    super
    (@all ||= []) << r
  end

  def report
    super
    dir = ENV["CI_REPORTS"] or return
    require "fileutils"
    FileUtils.mkdir_p(dir)
    rows = @all.sort_by { |r| [r.klass, r.name] }
    File.open(File.join(dir, "junit.xml"), "w") do |f|
      f.puts %(<testsuite tests="#{count}" failures="#{failures}" errors="#{errors}" skipped="#{skips}">)
      rows.each { |r| f.puts %(<testcase classname="#{r.klass}" name="#{r.name}" result="#{r.result_code}"/>) }
      f.puts "</testsuite>"
    end
    return unless ENV["GITHUB_ACTIONS"]
    File.open(ENV.fetch("GITHUB_STEP_SUMMARY"), "a") do |f|
      f.puts "| test | result |", "|---|---|"
      rows.each { |r| f.puts "| #{r.klass}##{r.name} | #{r.result_code} |" }
    end
    File.open(ENV.fetch("GITHUB_OUTPUT"), "a") do |f|
      f.puts "failed=#{failures + errors}", "total=#{count}"
      f.puts "names<<EOT", rows.reject(&:passed?).map { |r| "#{r.klass}##{r.name}" }, "EOT"
    end
    rows.reject(&:passed?).each do |r|
      puts "::error file=#{r.source_location[0].sub("#{Dir.pwd}/", "")},line=#{r.source_location[1]}::#{r.name}"
    end
  end
end

module Minitest
  def self.plugin_ci_init(options)
    reporter << CiReporter.new(options[:io], options)
  end
  extensions << "ci"
end
