require "minitest/autorun"
require "quick"
class T < Minitest::Test
  def test_sum = assert_equal(13, Quick.sum([1, 2, 3]))
  def test_nil = assert_raises(TypeError) { Quick.sum([nil]) }
end
