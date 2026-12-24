import json,os,sys
e=os.environ
print("DIFF::dk%s="%("post" if e.get("STATE_s") else "")+json.dumps([sys.argv[2:],e["E1"],e["E2"],e["E3"],e.get("STATE_s")]))
open(e["GITHUB_STATE"],"a").write("s=1\n");open(e["GITHUB_OUTPUT"],"a").write("o=/github/workspace/x\n")
