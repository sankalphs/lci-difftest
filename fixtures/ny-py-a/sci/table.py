from model import decay

for t in range(0, 11, 5):
    print(f"{t},{decay(80, 5, t):.3f}")
