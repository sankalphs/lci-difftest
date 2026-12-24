cache = {}
def tag(name):
    """planted bug: hidden state, so the result depends on the order of the tests"""
    cache.setdefault("first", name); return cache["first"]
def norm(s):
    return s.strip().lower()        # planted bug for hypothesis: not idempotent for some letters
def pick(names):
    return list(set(names))[0]      # planted bug: hash order
