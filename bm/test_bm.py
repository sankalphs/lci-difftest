def work():
    return sum(i * i for i in range(20000))


def test_work(benchmark):
    benchmark.pedantic(work, rounds=30, warmup_rounds=5)
