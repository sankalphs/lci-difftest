import os, sys
def mean(xs):
    if not xs: raise ValueError("empty")
    return sum(xs) / len(xs)
def cfgdir(): return os.path.join(os.path.expanduser("~"), ".ptapp")
def main():
    print("mean", mean([int(a) for a in sys.argv[1:]]))
