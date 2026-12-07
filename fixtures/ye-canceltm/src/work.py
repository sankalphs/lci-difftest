import sys, time

def work(seconds):
    end = time.time() + seconds
    n = 0
    while time.time() < end:
        time.sleep(1)
        n += 1
    return n


if __name__ == "__main__":
    print("worked", work(int(sys.argv[1])))
