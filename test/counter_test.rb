# frozen_string_literal: true

require "test_helper"

class CounterTest < Minitest::Test
  def setup
    @c = Textstat::Counter.new
  end

  def test_words
    assert_equal({ "a" => 2, "b" => 1 }, @c.words("a b A"))
  end

  def test_top
    assert_equal [["a", 2], ["b", 2]], @c.top("b a b a", 2)
  end

  def test_unicode
    assert_equal "żółć", @c.longest("ab żółć")
  end
end
