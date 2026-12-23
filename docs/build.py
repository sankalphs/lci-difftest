"""Static site: markdown-like files to html; --strict fails on a broken link."""
import html, os.path, pathlib, re, sys
src, out = pathlib.Path("docs/content"), pathlib.Path("site")
pages = {p.relative_to(src).with_suffix(".html").as_posix(): p for p in sorted(src.rglob("*.md"))}
broken = []
for name, p in pages.items():
    body = []
    for n, line in enumerate(p.read_text("utf-8").splitlines(), 1):
        def link(m):
            t = m[2]
            if not t.startswith("http") and os.path.normpath((pathlib.PurePosixPath(name).parent / t).as_posix()).replace(".md", ".html") not in pages:
                broken.append((p, n, t))
            return f'<a href="{t.replace(".md", ".html")}">{m[1]}</a>'
        line = re.sub(r"\[(.*?)\]\((.*?)\)", link, html.escape(line, quote=False))
        m = re.match(r"(#+) (.*)", line)
        body.append(f"<h{len(m[1])}>{m[2]}</h{len(m[1])}>" if m else f"<p>{line}</p>" if line else "")
    f = out / name
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text("<!doctype html>\n" + "\n".join(body) + "\n", "utf-8")
for p, n, t in broken:
    print(f"::{'error' if '--strict' in sys.argv else 'warning'} file={p},line={n},title=broken link::{t}")
print(f"DIFF::pages={len(pages)} broken={len(broken)}")
sys.exit(bool(broken) and "--strict" in sys.argv)
