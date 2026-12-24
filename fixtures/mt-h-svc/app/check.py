import os, socket
s = socket.create_connection(("127.0.0.1", int(os.environ["PORT"])))
s.sendall(open("app/cmd.txt", "rb").read().replace(b"\n", b"\r\n"))
r = s.recv(100)
print("DIFF::reply=" + r.decode().strip().replace("\r\n", "|"))
assert not r.startswith(b"-"), r
