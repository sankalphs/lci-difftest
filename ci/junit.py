import glob, os, sys, xml.etree.ElementTree as ET

rows = []
for f in sorted(glob.glob(sys.argv[2] + "/**/TEST-*.xml", recursive=True)):
    for c in ET.parse(f).getroot().iter("testcase"):
        st = "F" if c.find("failure") is not None else "S" if c.find("skipped") is not None else "."
        rows.append(f"{c.get('classname')}.{c.get('name').rstrip('()')}={st}")
print(f"DIFF::{sys.argv[1]}=" + ";".join(sorted(rows)))
with open(os.environ["GITHUB_OUTPUT"], "a") as o:
    o.write("failed<<E_O_F\n" + "\n".join(r for r in rows if r.endswith("F")) + "\nE_O_F\n")
