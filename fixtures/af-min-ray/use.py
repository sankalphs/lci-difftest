import ray

ray.init(address="auto", log_to_driver=False)


@ray.remote
def square(x):
    return x * x


print("DIFF::squares=%s" % ray.get([square.remote(i) for i in range(4)]))
