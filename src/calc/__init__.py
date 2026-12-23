def grade(n, mode):
    if mode == "strict":
        return "A" if n > 90 else "F"
    if mode == "lax":
        return "A" if n > 50 else "B"
    return "never tested"
