import json
import numpy as np

d = np.loadtxt("work/features.csv", delimiter=",", skiprows=1)
rng = np.random.default_rng(42)
idx = rng.permutation(len(d)); tr = d[idx[:200]]
X = np.c_[np.ones(len(tr)), tr[:, [0, 1, 3]]]; y = tr[:, 2]
w = np.zeros(4)
for _ in range(300):
    w -= 0.1 * X.T @ (1 / (1 + np.exp(-X @ w)) - y) / len(y)
json.dump({"w": [round(float(v), 6) for v in w]}, open("work/model.json", "w"))
