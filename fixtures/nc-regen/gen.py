import re
open("gen/api.txt","w").write("\n".join(re.findall(r"def (\w+)",open("api.py").read()))+"\n")
open("gen/extra.txt","w").write("new\n")
