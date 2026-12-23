# frozen_string_literal: true

require "minitest/autorun"
require "net/http"

class ApiTest < Minitest::Test
  BASE = URI("http://127.0.0.1:#{ENV.fetch("API_PORT")}")

  def http(&) = Net::HTTP.start(BASE.host, BASE.port, nil, &)

  def test_a_put
    assert_equal "201", http { |h| h.put("/kv/x", "1").code }
  end

  def test_b_get
    assert_equal "1", http { |h| h.get("/kv/x").body }
  end

  # planted: the service answers 404
  def test_missing
    assert_equal "204", http { |h| h.get("/kv/nope").code }
  end
end
