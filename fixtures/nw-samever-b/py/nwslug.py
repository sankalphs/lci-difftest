def slug(s):
    return s.lower().replace(" ", "-")


def main():
    import sys
    print(slug(sys.argv[1]))
