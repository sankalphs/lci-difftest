import tomli_w


def decay(n0: float, half: float, t: float) -> float:
    return n0 * 0.5 ** (t // half + 1)


def dump(rows) -> str:
    return tomli_w.dumps({"rows": rows})
