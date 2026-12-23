def slug(s):
    return s.strip().lower().replace(" ", "-")


def main():
    import sys
    print(slug(sys.argv[1]))
