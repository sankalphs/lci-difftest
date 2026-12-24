import subprocess

raise SystemExit(subprocess.run(["lci", "run", "--json", "--no-cache"]).returncode)
