import os, socket, time

host, port, retries = os.environ.get("REDIS_HOST", "redis"), int(os.environ.get("REDIS_PORT", "0")), int(os.environ.get("RETRIES", "1"))


def cmd(s, *a):
    s.sendall(("*%d\r\n" % len(a) + "".join("$%d\r\n%s\r\n" % (len(x), x) for x in a)).encode())
    return s.recv(1024).decode().strip()


for i in range(retries):
    try:
        s = socket.create_connection((host, port), 3)
        break
    except OSError as e:
        print("try", i, type(e).__name__)
        time.sleep(1)
else:
    raise SystemExit("no redis")
print("DIFF::set=" + cmd(s, "SET", "a", "1"))
cmd(s, "SET", "b", "2")
print("DIFF::get=" + cmd(s, "GET", "b").split()[-1])
with open(os.environ["GITHUB_OUTPUT"], "a") as f:
    f.write("keys=" + cmd(s, "DBSIZE") + "\n")
