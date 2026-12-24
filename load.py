"""A server test with 1500 open connections."""
import socket

srv = socket.create_server(("127.0.0.1", 0), backlog=2048)
conns = []
for _ in range(750):
    conns.append(socket.create_connection(srv.getsockname()))
    conns.append(srv.accept()[0])
print("DIFF::connections=%d" % len(conns))
