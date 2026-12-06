"""Write the tool version to GITHUB_OUTPUT as a Windows tool would: UTF-16LE."""
import os

with open(os.environ["GITHUB_OUTPUT"], "ab") as f:
    f.write("version=1.2.3\n".encode("utf-16-le"))
print("emitted")
