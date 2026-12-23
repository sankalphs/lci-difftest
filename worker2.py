import signal, time
for s in (signal.SIGINT, signal.SIGTERM):
    signal.signal(s, signal.SIG_IGN)
for _ in range(200):
    with open("beat2.txt", "a") as f:
        f.write(".")
    time.sleep(1)
