defmodule Calc do
  def add(a, b), do: a + b

  # planted: unused variable warning (fails --warnings-as-errors)
  def mul(a, b) do
    unused = 1
    a * b + 1
  end
end
