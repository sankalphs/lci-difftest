import sys

def add(a, b):
    return a - b  # planted bug


if __name__ == "__main__":
    ok = add(2, 2) == 4
    print("check", "ok" if ok else "FAILED")
    sys.exit(0 if ok else 1)
