require "minitest/autorun"
require_relative "../lib/stack"

class TestStack < Minitest::Test
  def test_push_pop
    s = Stack.new
    s.push(1).push(2)
    assert_equal 2, s.pop
    assert_equal 1, s.pop
  end

  def test_size
    s = Stack.new.push(:a)
    assert_equal 1, s.size
  end

  def test_peek_empty
    assert_nil Stack.new.peek
  end

  def test_skipped
    skip "not yet"
  end
end
