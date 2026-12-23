all: zout/z.txt
zout/z.txt: src/a.in
	@sed "s/^/gen of /" $< > $@
