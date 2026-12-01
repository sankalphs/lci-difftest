require "spec"
require "../src/ledger"
it("day") { Ledger.day(1767193200_i64).should eq "2025-12-31" }
