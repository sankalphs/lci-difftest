"""Merge surefire XML files: DIFF lines, step summary, outputs."""
import glob, os, sys, xml.etree.ElementTree as ET

rows, tot, bad = [], 0, 0
for f in sorted(glob.glob(sys.argv[2] + "/**/TEST-*.xml", recursive=True)):
    r = ET.parse(f).getroot()
    tot += int(r.get("tests")); bad += int(r.get("failures")) + int(r.get("errors"))
    for c in r.iter("testcase"):
        st = "F" if c.find("failure") is not None else "E" if c.find("error") is not None else "S" if c.find("skipped") is not None else "."
        rows.append(f"{c.get('classname').split('.')[-1]}.{c.get('name')}={st}")
    props = {p.get("name"): p.get("value") for p in r.iter("property")}
    print(f"DIFF::{sys.argv[1]}.{r.get('name')}.props=" + ",".join(str(props.get(k)) for k in ("user.timezone", "file.encoding", "user.language", "java.specification.version")))
print(f"DIFF::{sys.argv[1]}.rows=" + ";".join(sorted(rows)))
with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as s:
    s.write("### surefire\n\n" + "\n".join("- " + r for r in sorted(rows)) + "\n")
with open(os.environ["GITHUB_OUTPUT"], "a") as o:
    o.write(f"tests={tot}\nfailed={bad}\n")
