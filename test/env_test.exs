defmodule Ledger.EnvTest do
  use ExUnit.Case

  test "local time zone" do
    assert :calendar.universal_time_to_local_time({{2024, 1, 1}, {0, 0, 0}}) == {{2024, 1, 1}, {0, 0, 0}}
  end

  test "home is writable and is the job home" do
    assert System.user_home!() == "/github/home"
    f = Path.join(System.user_home!(), "x-#{System.unique_integer([:positive])}")
    File.write!(f, "x")
    assert File.read!(f) == "x"
  end

  test "stdout is no tty" do
    refute match?({:ok, _}, :io.columns())
  end
end
