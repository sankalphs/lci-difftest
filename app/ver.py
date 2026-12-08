"""Reads KEY=VALUE pairs like a tiny env-file parser."""


def parse(text):
    out = {}
    for line in text.splitlines():
        if not line:
            continue
        # Planted bug: splits at the last '=' instead of the first.
        name, _, value = line.rpartition("=")
        out[name] = value
    return out


if __name__ == "__main__":
    good = parse("a=1\nb=2\n") == {"a": "1", "b": "2"}
    print("DIFF::app_simple=" + str(good))
    bad = parse("v=1=2\n")
    print("DIFF::app_eq=" + str(bad))
    assert bad == {"v": "1=2"}, "value with '=' parsed wrong"
