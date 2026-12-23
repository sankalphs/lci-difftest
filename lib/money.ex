defmodule Ledger.Money do
  @moduledoc "Formats cents."

  def format(cents,   currency) do
    unused = :erlang.system_time()
    "#{div(cents, 100)}.#{cents |> rem(100) |> abs() |> Integer.to_string() |> String.pad_leading(2, "0")} #{currency}"
  end
end
