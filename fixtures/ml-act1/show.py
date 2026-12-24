import json, os, sys
k = sys.argv[1]
print("DIFF::%s=%s" % (k, json.dumps([a if len(a) < 500 else "len%d" % len(a) for a in sys.argv[2:]], ensure_ascii=False)))
if k.startswith("env"):
    N = ["a.b", "a-b", "a b", "1a", "\u00e4", "-e", "x=y", "a\"b", "a'c", "a\\", "a$b", "low", "a,b", "a:b", "#h", "a\tb", "FOO", "x"]
    print("DIFF::%s_v=%s" % (k, json.dumps({a: (b if len(b) < 500 else "len%d" % len(b)) for a, b in sorted(os.environ.items()) if a.startswith(("V_", "INPUT_")) or a in N}, ensure_ascii=False)))
