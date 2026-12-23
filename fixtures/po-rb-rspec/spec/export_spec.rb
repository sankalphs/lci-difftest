# frozen_string_literal: true

require "tmpdir"

RSpec.describe "export" do
  it "writes a file with mode 0644" do
    Dir.mktmpdir do |d|
      Ledger.new.add("2026-01-01 1 a").export("#{d}/x")
      expect(format("%o", File.stat("#{d}/x").mode & 0o777)).to eq("644")
    end
  end

  # planted: not true for the hidden file from git
  it "finds the fixture", :slow do
    expect(File.exist?("spec/data/missing.txt")).to be true
  end

  it "cannot write below a missing directory" do
    expect { Ledger.new.export("/nonexistent/dir/x") }.to raise_error(Errno::ENOENT)
  end

  it "gives a pending example" do
    pending "later"
    raise "x"
  end
end
