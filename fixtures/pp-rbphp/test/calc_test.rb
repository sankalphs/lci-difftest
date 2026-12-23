require 'minitest/autorun'
require_relative '../lib/calc'
class CalcTest < Minitest::Test
  def test_ok = assert_equal(3, Calc.new.add(1, 2))
  def test_planted = assert_equal(5, Calc.new.add(2, 2))
  def test_error = raise('boom')
  def test_skip = skip('why')
end
