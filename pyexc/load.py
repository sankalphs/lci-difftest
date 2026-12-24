def load(path):
    with open(path) as f:
        return f.read()


def main():
    return load("missing.cfg")


main()
