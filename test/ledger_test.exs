defmodule LedgerTest do
  use ExUnit.Case

  test "posts" do
    l = Ledger.new() |> Ledger.post(:a, 5) |> Ledger.post(:a, 6)
    assert Ledger.balance(l, :a) == 11
  end

  test "transfer to self keeps the balance" do
    l = Ledger.new() |> Ledger.post(:a, 5)
    assert Ledger.balance(Ledger.transfer(l, :a, :a, 5), :a) == 5
  end
end
