import importlib.util

for mod in ["tomli", "exceptiongroup", "typing_extensions", "six"]:
    found = importlib.util.find_spec(mod) is not None
    print("DIFF::dep_%s=%s" % (mod, "installed" if found else "absent"))
