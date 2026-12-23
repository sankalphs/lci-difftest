load("//rules:table.bzl", "table")

table(
    name = "dishes",
    src = "dishes.csv",
)

genrule(
    name = "channel",
    outs = ["channel.h"],
    cmd = "awk '/STABLE_CHANNEL/ {printf \"#define CHANNEL \\\"%s\\\"\\n\", $$2}' bazel-out/stable-status.txt > $@",
    stamp = True,
)

cc_binary(
    name = "menu",
    srcs = [
        "menu.c",
        ":channel",
        ":dishes",
    ],
    copts = ["-Wall"],
)

sh_test(
    name = "menu_test",
    size = "small",
    srcs = ["menu_test.sh"],
    data = [":menu"],
)

sh_test(
    name = "shell_test",
    size = "small",
    srcs = ["env_test.sh"],
)
