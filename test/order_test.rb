# frozen_string_literal: true

require "test_helper"

# planted: order dependent through the class level cache
class OrderTest < Minitest::Test
  def self.test_order = :alpha

  def test_a_fill
    Textstat::Counter.new.words("order probe")
    assert Textstat::Counter.cache.key?("order probe")
  end

  def test_b_read
    assert Textstat::Counter.cache.key?("order probe"), "needs test_a_fill first"
  end
end
