import argparse, os, re, sys

def find(text, version):
    for n, l in enumerate(text.splitlines(), 1):
        m = re.match(r"## \[?v?" + re.escape(version) + r"\]?(?: - (\S+))?", l)
        if m: return n, m.group(1)
    return None, None

def main():
    p = argparse.ArgumentParser(); p.add_argument("--file"); p.add_argument("--version"); a = p.parse_args()
    n, date = find(open(a.file).read(), a.version)
    with open(os.environ["GITHUB_OUTPUT"], "a") as f: f.write(f"found={str(n is not None).lower()}\nline={n or ''}\n")
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f: f.write(f"| {a.version} | {n} |\n")
    if n is None: print(f"::error file={a.file}::no entry for {a.version}"); return 1
    if date is None and os.environ["INPUT_STRICT"] == "true": print(f"::error file={a.file},line={n}::no date"); return 2
    open("report.txt", "a").write(a.version + "\n")
    return 0

if __name__ == "__main__": sys.exit(main())
