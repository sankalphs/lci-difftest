import re, sys, traceback

bad = 0
for p in sys.argv[1:]:
    text = open(p, encoding="utf-8").read()
    for m in re.finditer(r"^```python\n(.*?)^```", text, re.S | re.M):
        line = text[: m.start()].count("\n") + 2
        try:
            exec(compile("\n" * (line - 1) + m.group(1), p, "exec"), {})
        except Exception as e:
            n = [f.lineno for f in traceback.extract_tb(e.__traceback__) if f.filename == p][-1]
            print("::error file=%s,line=%d::%s: %s" % (p, n, type(e).__name__, e)); print("DIFF::bad_%d=%s" % (bad, "%s-%d" % (p.split("/")[-1], n))); bad += 1
sys.exit(bad)
