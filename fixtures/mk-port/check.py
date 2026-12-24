import socket, time
for _ in range(50):
    try:
        c = socket.create_connection(("127.0.0.1", 9471)); break
    except OSError:
        time.sleep(0.1)
else:
    raise SystemExit("server did not start")
c.sendall(b"hi\n"); print("DIFF::reply=" + c.makefile().readline().strip())
