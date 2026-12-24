import hashlib, multiprocessing as mp, os, subprocess, sys
from multiprocessing import shared_memory

import numba, numpy as np, onnx, onnxruntime as ort
from onnx import TensorProto, helper
from sklearn.datasets import make_classification
from sklearn.linear_model import LogisticRegression
from threadpoolctl import threadpool_info


def d(k, v):
    print(f"DIFF::{k}={v}")


def sha(a):
    return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()[:12]


@numba.njit(cache=True, parallel=True)
def total(a):
    s = 0.0
    for i in numba.prange(len(a)):
        s += a[i]
    return s


def work(n):
    return n * n


if __name__ == "__main__":
    rng = np.random.default_rng(7)
    a = rng.random((200, 200))
    d("rng", sha(a))
    d("sum", total(np.arange(1000.0)))
    d("threads_env", [os.environ.get(k) for k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMBA_NUM_THREADS", "MPLBACKEND", "CUDA_VISIBLE_DEVICES", "PYTHONHASHSEED", "HF_HOME")])
    d("blas_is_cores", all(p["num_threads"] == min(os.cpu_count(), 64) for p in threadpool_info() if p["user_api"] == "blas"))
    d("hashseed_random", len({subprocess.check_output([sys.executable, "-c", "print(hash('a'))"]) for _ in range(4)}) > 1)
    x, y = make_classification(300, random_state=1)
    d("score", round(LogisticRegression().fit(x, y).score(x, y), 3))
    with mp.get_context("spawn").Pool(2) as p:
        d("pool", p.map(work, range(5)))
    with mp.Manager() as m:
        d("manager", m.dict(a=1).copy())
    s = shared_memory.SharedMemory(create=True, size=64 << 20)
    s.buf[-1] = 7
    s.close(); s.unlink()
    d("shm", "64M")
    g = helper.make_graph([helper.make_node("Relu", ["x"], ["y"])], "g", [helper.make_tensor_value_info("x", TensorProto.FLOAT, [3])], [helper.make_tensor_value_info("y", TensorProto.FLOAT, [3])])
    m = helper.make_model(g, opset_imports=[helper.make_opsetid("", 17)], ir_version=10)
    r = ort.InferenceSession(m.SerializeToString(), providers=ort.get_available_providers())
    d("onnx", r.run(None, {"x": np.array([-1, 0, 2], np.float32)})[0].tolist())
    d("providers", ort.get_available_providers())
