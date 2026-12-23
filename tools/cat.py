import json, os, socket, sys

s = socket.socket(socket.AF_UNIX); s.settimeout(5); s.connect(os.environ["CATALOG_SOCK"])
s.sendall((sys.argv[1] + "\n").encode()); print(s.makefile().readline().strip())
