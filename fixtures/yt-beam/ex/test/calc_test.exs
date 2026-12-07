defmodule CalcTest do
  use ExUnit.Case

  @tag :pass
  test "add" do
    assert Calc.add(1, 2) == 3
  end

  test "mul (planted failure)" do
    assert Calc.mul(2, 3) == 6
  end
end
