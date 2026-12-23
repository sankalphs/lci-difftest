require "minitest/autorun"
require_relative "../lib/calc"

class CalcTest < Minitest::Test
  def self.test_order = :alpha

  def test_add
    assert_equal 5, Calc.new.add(2, 2)
  end

  def test_div
    Calc.new.div(1, 0)
  end

  def test_ok
    assert true
  end
end
