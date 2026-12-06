from calc import add


def total(xs):
    out = 0
    for x in xs:
        out = add(out, x)
    return out
