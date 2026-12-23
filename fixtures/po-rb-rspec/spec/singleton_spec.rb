# frozen_string_literal: true

RSpec.describe "singleton" do
  it "fills the shared ledger" do
    Ledger.instance.add("2026-01-01 1 a")
    expect(Ledger.instance.entries.size).to eq(1)
  end
end
