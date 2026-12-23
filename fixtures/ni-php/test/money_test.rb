require 'minitest/autorun'
require 'money'
class MoneyTest < Minitest::Test
  def test_add = assert_equal(3, (Money.new(1) + Money.new(2)).c)
  def test_eq = assert_equal(Money.new(1), Money.new(1))
end
