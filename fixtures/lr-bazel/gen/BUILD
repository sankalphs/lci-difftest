genrule(name = "gen", srcs = ["//:schema.txt"], outs = ["gen.txt"], cmd = "sed -n 's/^default: //p' $< > $@", visibility = ["//visibility:public"])
genrule(name = "stamped", outs = ["stamp.txt"], cmd = "grep -E 'SUBJECT|DIRTY|_CI' bazel-out/stable-status.txt > $@", stamp = 1)
