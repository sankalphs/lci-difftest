"""Release notes header: a compare link from the push URL of origin."""
import re
import subprocess
import sys

url = subprocess.run(["git", "remote", "get-url", "--push", "origin"], check=True, capture_output=True, text=True).stdout.strip()
m = re.fullmatch(r"(?:https://github\.com/|git@github\.com:)([^/]+/[^/]+?)(?:\.git)?", url)
if not m:
    sys.exit(f"origin is not a GitHub repository: {url}")
print(f"DIFF::link=https://github.com/{m[1]}/compare/v1...v2")
