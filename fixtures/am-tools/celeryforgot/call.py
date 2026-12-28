import importlib, sys
t = importlib.import_module(sys.argv[1]).total
r = t.delay([1, 2]).get(timeout=20)
print("total", r)
sys.exit(r != 3)
