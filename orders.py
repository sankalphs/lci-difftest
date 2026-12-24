import threading
lock = threading.Lock()

def total(items):
    return sum(q * p for q, p in items)

def sync(items):
    with lock:
        with lock:                     # planted bug: deadlock, so the test never ends
            return len(items)
