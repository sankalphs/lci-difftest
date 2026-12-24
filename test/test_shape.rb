# frozen_string_literal: true

require "test_helper"

class TestShape < Minitest::Test
  def test_that_it_has_a_version_number
    refute_nil ::Shape::VERSION
  end

  def test_it_does_something_useful
    assert_equal 6, ::Shape.area(2, 3)
  end
end
