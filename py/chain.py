from calc import boom
try:
    boom(1)
except ValueError as e:
    raise RuntimeError('chained') from e
