genrule(name = "app", srcs = ["src.txt"], outs = ["app.txt"], cmd = "tr a-z A-Z < $< > $@")
sh_test(name = "t", srcs = ["t.sh"], data = [":app"])
