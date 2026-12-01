require "spec"
require "../src/ledger"
describe Ledger do
  it "adds" { Ledger.add(1, 2).should eq 3 }
  it "keeps the sum of a split (property)" do
    r = Random.new(ENV["SEED"].to_i)
    20.times do
      t = r.rand(1..1000); n = r.rand(1..9)
      fail "seed #{ENV["SEED"]}: #{t}/#{n}" unless Ledger.split(t, n).sum == t
    end
  end
end
