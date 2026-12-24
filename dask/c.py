from distributed import Client
c = Client("127.0.0.1:8786", timeout=8)
print(c.submit(sum, [1, 2]).result(timeout=20))
c.shutdown()
