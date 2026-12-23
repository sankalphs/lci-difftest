import sys

from . import __version__, slug


def main():
    print(__version__, slug(" ".join(sys.argv[1:])))
