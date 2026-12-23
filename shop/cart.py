"""Cart totals. Planted bug: the discount is applied twice for more than 10 items."""


def total(prices, discount=0.0):
    t = sum(prices) * (1 - discount)
    if len(prices) > 10:
        t *= 1 - discount
    return round(t, 2)
