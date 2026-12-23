import pathlib
import sys

import nytext

want = pathlib.Path("VERSION").read_text().strip()
print(f"DIFF::version={nytext.__version__}")
if nytext.__version__ != want:
    sys.exit(f"installed {nytext.__version__}, not {want}")
if "--strict" in sys.argv and not pathlib.Path("CHANGES.md").read_text().startswith(f"# {want}"):
    print(f"::error file=pkg/CHANGES.md,line=1::no entry for {want}")
    sys.exit(3)
