import time

for i in range(1, 26):
    with open("deploy.log", "a") as f:
        f.write("part %d\n" % i)
    time.sleep(1)
