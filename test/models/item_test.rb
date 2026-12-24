require "test_helper"

class ItemTest < ActiveSupport::TestCase
  test "name" do
    assert_not Item.new.valid?
  end
end
