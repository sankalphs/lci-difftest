# frozen_string_literal: true

RSpec.describe Ledger do
  it "parses" do
    expect(described_class.new.add("2026-01-01 1.5 tea").entries.first.amount).to eq(BigDecimal("1.5"))
  end

  it "sums without float error" do
    l = described_class.new
    3.times { l.add("2026-01-01 0.1 x") }
    expect(l.total.to_s).to eq("0.3")
  end

  it "refuses text" do
    expect { described_class.new.add("x y") }.to raise_error(ArgumentError, /bad entry/)
  end

  # planted: shares state with singleton_spec.rb
  it "starts empty" do
    expect(described_class.instance.entries).to be_empty
  end
end
