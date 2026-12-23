"""A rule that turns a csv file into X-macro lines."""

def _table_impl(ctx):
    out = ctx.actions.declare_file(ctx.attr.name + ".h")
    ctx.actions.run_shell(
        inputs = [ctx.file.src],
        outputs = [out],
        command = "sed 's/^\\(.*\\),\\(.*\\)$/DISH(\"\\1\", \\2)/' {} > {}".format(ctx.file.src.path, out.path),
        mnemonic = "Table",
    )
    return [DefaultInfo(files = depset([out]))]

table = rule(
    implementation = _table_impl,
    attrs = {"src": attr.label(allow_single_file = [".csv"])},
)
