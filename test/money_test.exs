defmodule Ledger.MoneyTest do
  use ExUnit.Case

  test "formats" do
    assert Ledger.Money.format(1205, "EUR") == "12.05 EUR"
  end
end
