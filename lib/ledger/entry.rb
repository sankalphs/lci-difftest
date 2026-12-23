# frozen_string_literal: true

class Ledger
  Entry = Struct.new(:date, :amount, :note) do
    def self.parse(text)
      d, a, *n = text.split(" ")
      raise ArgumentError, "bad entry: #{text}" unless a&.match?(/\A-?\d+(\.\d+)?\z/)

      new(d, BigDecimal(a), n.join(" "))
    end

    def to_s
      "#{date} #{amount.to_s("F")} #{note}"
    end
  end
end
