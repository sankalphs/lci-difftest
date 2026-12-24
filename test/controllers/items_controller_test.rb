require "test_helper"

class ItemsControllerTest < ActionDispatch::IntegrationTest
  test "index" do
    Item.create!(name: "a")
    get items_url(q: "a")
    assert_equal "a", response.body
  end

  test "key of the author's machine" do
    assert_equal "abc", Rails.application.credentials.dig(:api_key)
  end
end
