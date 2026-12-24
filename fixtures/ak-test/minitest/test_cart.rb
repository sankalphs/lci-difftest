$LOAD_PATH.unshift(*Dir["#{ENV['RUNNER_TEMP']}/gems/gems/*/lib"])
require 'minitest/autorun'
require './cart'

class CartTest < Minitest::Test
  def test_discount
    assert_equal 180, total(200, 10)
  end

  def test_plain
    assert_equal 200, total(200)
  end
end
