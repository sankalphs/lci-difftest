# frozen_string_literal: true

require_relative "lib/textstat/version"

Gem::Specification.new do |s|
  s.name = "textstat"
  s.version = Textstat::VERSION
  s.summary = "Word counts"
  s.authors = ["fixture"]
  s.license = "MIT"
  s.homepage = "https://example.invalid/textstat"
  s.required_ruby_version = ">= 3.0"
  # planted: the pattern drops lib/textstat/cli.rb; git ls-files needs a work tree
  s.files = `git ls-files -z -- lib exe LICENSE`.split("\x0").reject { |f| f.include?("/cli") }
  s.bindir = "exe"
  s.executables = ["textstat"]
end
