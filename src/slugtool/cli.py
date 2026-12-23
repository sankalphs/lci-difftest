import sys
from .core import slug


def main():
    if len(sys.argv) < 2:
        print("usage: slugcli TEXT", file=sys.stderr)
        return 3
    print(slug(sys.argv[1]))
