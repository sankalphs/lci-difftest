def total(prices, discount=0):
    s = sum(prices)
    return s - s * discount / 10
