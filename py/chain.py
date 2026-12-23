def a():
    raise ValueError("inner")


try:
    a()
except ValueError as e:
    raise RuntimeError("outer: with colon") from e
