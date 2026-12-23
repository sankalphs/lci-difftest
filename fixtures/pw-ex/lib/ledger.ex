defmodule Ledger do
  @moduledoc "A small double entry ledger."

  def new, do: %{}

  def post(ledger, account, amount) when is_integer(amount) do
    Map.update(ledger, account, amount, &(&1 + amount))
  end

  def balance(ledger, account), do: Map.get(ledger, account, 0)

  # BUG: a transfer to the same account doubles the amount
  def transfer(ledger, from, to, amount) do
    base = %{from => balance(ledger, from) - amount, to => balance(ledger, to) + amount}
    Map.merge(ledger, base)
  end

  def total(ledger), do: ledger |> Map.values() |> Enum.sum()
end
