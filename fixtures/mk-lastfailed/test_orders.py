from orders import sync, total

def test_total():
    assert total([(2, 3), (1, 4)]) == 10

def test_sync():
    assert sync([1, 2]) == 2
