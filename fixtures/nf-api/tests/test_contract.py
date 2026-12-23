import os, requests
U = os.environ["API_URL"]
def test_health(): assert requests.get(U + "/healthz").json()["rev"] == os.environ["REV"]
def test_empty_then_create():
    assert requests.get(U + "/orders").json() == [{"id": 1, "item": "seed", "qty": 1}]
    assert requests.post(U + "/orders", json={"item": "tea", "qty": 2}).status_code == 201
def test_404(): assert requests.get(U + "/nope").status_code == 404
def test_negative(): assert requests.post(U + "/orders", json={"item": "x", "qty": -1}).status_code == 422
