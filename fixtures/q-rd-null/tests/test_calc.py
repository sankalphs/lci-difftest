import sys


def add(a, b):
    return a - b  # planted bug


if __name__ == "__main__":
    got = add(2, 3)
    if got != 5:
        print(f"FAIL add(2, 3) = {got}, want 5")
        sys.exit(1)
    print("ok")
