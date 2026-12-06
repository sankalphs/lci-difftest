defmodule CalcTest do
  use ExUnit.Case

  test "add works" do
    assert Calc.add(2, 3) == 5
  end

  @tag :planted
  test "planted failure" do
    assert Calc.add(2, 2) == 5
  end
end
