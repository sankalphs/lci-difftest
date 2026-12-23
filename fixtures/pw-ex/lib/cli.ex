defmodule Ledger.CLI do
  @moduledoc false

  def main(["sum" | nums]) do
    IO.puts(nums |> Enum.map(&String.to_integer/1) |> Enum.sum())
  end

  def main(["home"]) do
    IO.puts(System.get_env("HOME") || "none")
  end

  def main(_) do
    IO.puts(:stderr, "usage: ledger sum N...")
    System.halt(64)
  end
end
