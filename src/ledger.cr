module Ledger
  extend self

  def add(a : Int32, b : Int32) : Int32
    a + b
  end

  # BUG: local day
  def day(ts : Int64) : String
    Time.unix(ts).to_local.to_s("%F")
  end

  def split(total : Int32, n : Int32) : Array(Int32)
    Array.new(n) { |i| total // n + (i < total % n ? 1 : 0) }
  end
end
