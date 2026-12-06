def parse_limit(value, default=20, maximum=100):
    """Parse a ?limit= query value."""
    if value is None or value == "":
        return default
    n = int(value)
    # bug: should clamp to maximum
    return max(n, 1)
