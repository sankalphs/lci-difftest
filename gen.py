import os,json
T=json.load(open("t.json"))
with open(os.environ["GITHUB_OUTPUT"],"a",encoding="utf-8",newline="") as f:
  for i,t in enumerate(T): f.write("t%03d<<EOFX\n%s\nEOFX\n"%(i,t))
