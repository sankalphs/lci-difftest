genrule(name = "lib", srcs = ["//gen"], outs = ["greet.sh"], cmd = "echo \"echo $$(cat $<) \\$$1\" > $@", executable = 1, visibility = ["//visibility:public"])
sh_test(name = "lib_test", srcs = ["lib_test.sh"], data = [":lib"], shard_count = 2)
