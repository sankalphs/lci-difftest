def check(n):
    if n < 0:
        raise ValueError('planted negative input')
    return n


check(-1)
