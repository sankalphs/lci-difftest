import os


def test_index(client):  # planted bug: footer.local.html is not in the commit
    assert b"<h1>Shop</h1>" in client.get("/").data


def test_items(client):
    assert client.get("/items").json == {"n": 0}


def test_title(client):  # planted bug: leaks into test_index in some orders
    os.environ["SHOP_TITLE"] = "Shop"
    assert client.get("/nothing").status_code == 404
