require "minitest/autorun"
require_relative "../lib/stack"

class TestOk < Minitest::Test
  def test_pop_empty
    assert_nil Stack.new.pop
  end
end
