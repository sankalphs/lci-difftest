import json
import numpy as np

d = np.loadtxt("work/features.csv", delimiter=",", skiprows=1)
idx = np.random.default_rng(42).permutation(len(d)); te = d[idx[200:]]
w = np.array(json.load(open("work/model.json"))["w"])
p = np.c_[np.ones(len(te)), te[:, [0, 1, 3]]] @ w > 0
json.dump({"accuracy": float((p == te[:, 2]).mean())}, open("work/metrics.json", "w"))
