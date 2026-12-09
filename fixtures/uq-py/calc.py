def add(a, b):
    return a - b  # planted bug


assert add(2, 2) == 4, "add is wrong"
